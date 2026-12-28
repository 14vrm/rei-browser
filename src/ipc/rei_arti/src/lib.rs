// SPDX-License-Identifier: MPL-2.0
//! Linked into Gecko for isolated utility diagnostics only. No sockets,
//! destinations, caller-supplied paths, control port or implicit bootstrap.
#[cfg(not(target_pointer_width = "64"))]
compile_error!("Rei Arti integration requires a 64-bit target");

use arti_client::{BootstrapBehavior, TorClient, config::TorClientConfigBuilder};
use std::sync::Mutex;
use tokio::runtime::{Builder, Runtime};

type Result<T> = std::result::Result<T, Box<dyn std::error::Error + Send + Sync>>;
struct Session {
    id: u64,
    // Destruction order matters. Release all handles before deleting storage.
    client: std::sync::Arc<TorClient<tor_rtcompat::PreferredRuntime>>,
    runtime: Runtime,
    root: tempfile::TempDir,
}

impl Session {
    fn open(id: u64) -> Result<Self> {
        let root = tempfile::Builder::new().prefix("rei-utility-").tempdir()?;
        let config = TorClientConfigBuilder::from_directories(
            root.path().join("state"),
            root.path().join("cache"),
        )
        .build()?;
        let runtime = Builder::new_multi_thread()
            .worker_threads(2)
            .enable_all()
            .build()?;
        let client = runtime.block_on(async {
            TorClient::builder()
                .config(config)
                .bootstrap_behavior(BootstrapBehavior::Manual)
                .create_unbootstrapped_async()
                .await
        })?;
        if client.bootstrap_status().ready_for_traffic() {
            return Err("unexpected bootstrap".into());
        }
        Ok(Self {
            id,
            client,
            runtime,
            root,
        })
    }

    fn close(self) -> bool {
        drop(self.client);
        drop(self.runtime);
        self.root.close().is_ok()
    }
}

static OWNER: Mutex<Option<Session>> = Mutex::new(None);

// Scalar-only ABI. Called from Gecko's serial background event target, never
// from the IPC main thread. A poisoned or busy slot is an error, never success.
#[unsafe(no_mangle)]
pub extern "C" fn rei_arti_transition(id: u64, start: u8) -> u8 {
    if id == 0 {
        return 0;
    }
    let Ok(mut slot) = OWNER.try_lock() else {
        return 0;
    };
    match start {
        1 if slot.is_none() => match Session::open(id) {
            Ok(session) => {
                *slot = Some(session);
                1
            } // offline only
            Err(_) => 0,
        },
        0 if slot.as_ref().is_some_and(|s| s.id == id) => {
            if slot.take().is_some_and(Session::close) {
                2
            } else {
                0
            }
        }
        _ => 0,
    }
}

#[cfg(test)]
mod tests {
    use super::*;
    // Invoked explicitly by tools/benchmarks/memory/arti.py in a fresh test
    // process. Fixed quiet intervals keep sampling out of transition timings.
    #[test]
    #[ignore]
    fn measure_offline() {
        use std::time::{Duration, Instant};
        let quiet = || std::thread::sleep(Duration::from_secs(3));
        println!("ARTI baseline");
        quiet();
        for id in 1..=5 {
            let start = Instant::now();
            assert_eq!(rei_arti_transition(id, 1), 1);
            println!("ARTI idle {}", start.elapsed().as_micros());
            quiet();
            let stop = Instant::now();
            assert_eq!(rei_arti_transition(id, 0), 2);
            println!("ARTI closed {}", stop.elapsed().as_micros());
            quiet();
        }
    }

    #[test]
    fn reject_stale_owner_and_recover_storage() {
        assert_eq!(rei_arti_transition(0, 1), 0);
        assert_eq!(rei_arti_transition(1, 2), 0);
        for id in 1..=5 {
            let begin = std::time::Instant::now();
            assert_eq!(rei_arti_transition(id, 1), 1);
            let startup = begin.elapsed();
            let path = OWNER
                .lock()
                .unwrap()
                .as_ref()
                .unwrap()
                .root
                .path()
                .to_owned();
            assert_eq!(rei_arti_transition(id, 1), 0);
            assert_eq!(rei_arti_transition(id + 1, 0), 0);
            let stop = std::time::Instant::now();
            assert_eq!(rei_arti_transition(id, 0), 2);
            eprintln!(
                "cycle={id} open_us={} close_us={}",
                startup.as_micros(),
                stop.elapsed().as_micros()
            );
            assert!(!path.exists());
            assert_eq!(rei_arti_transition(id, 0), 0);
        }
    }
}
