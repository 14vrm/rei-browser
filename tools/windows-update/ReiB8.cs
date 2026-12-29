// MPL-2.0. Compiled separately for each isolated x64 application.
using System;
using System.Diagnostics;
using System.IO;
using System.IO.Compression;
using System.Net;
using System.Net.Security;
using System.Security.Cryptography;
using System.Security.Cryptography.X509Certificates;
using System.Text;
using System.Text.RegularExpressions;
using System.Threading;
using System.Threading.Tasks;

class ReiB8 {
    static readonly string Slot = AppDomain.CurrentDomain.BaseDirectory.TrimEnd('\\');
    static readonly string Root = Path.Combine(Environment.GetFolderPath(
        Environment.SpecialFolder.LocalApplicationData), "ReiB8Lab", Config.Run);
    static string At(string name) { return Path.Combine(Root, name); }
    static string Hex(byte[] data) { return BitConverter.ToString(data).Replace("-", ""); }
    static void Report(string state) {
        File.AppendAllText(At("events.log"), DateTime.UtcNow.ToString("o") + " " +
            Config.Id + " " + state + "\n");
        File.WriteAllText(At("status.tmp"), state);
        if (File.Exists(At("status"))) File.Replace(At("status.tmp"), At("status"), null);
        else File.Move(At("status.tmp"), At("status"));
    }
    static void Require(bool ok, string message) {
        if (!ok) throw new InvalidDataException(message);
    }
    static void Fetch(string name, Stream dest, long limit) {
        var req = (HttpWebRequest)WebRequest.Create(Config.Endpoint + name);
        req.Proxy = null;
        req.AllowAutoRedirect = false;
        req.Timeout = req.ReadWriteTimeout = 15000;
        req.ServerCertificateValidationCallback = (sender, cert, chain, errors) => {
            if (cert == null || (errors & ~SslPolicyErrors.RemoteCertificateChainErrors) != 0)
                return false;
            // This exact ephemeral self-signed leaf is the fixture's only trust anchor.
            using (var sha = SHA256.Create())
            using (var leaf = new X509Certificate2(cert)) {
                return Hex(sha.ComputeHash(cert.GetRawCertData())) == Config.Leaf &&
                    DateTime.Now >= leaf.NotBefore && DateTime.Now < leaf.NotAfter;
            }
        };
        using (var response = (HttpWebResponse)req.GetResponse())
        using (var input = response.GetResponseStream()) {
            long left = response.ContentLength;
            Require(response.StatusCode == HttpStatusCode.OK && left > 0 && left <= limit,
                    "Unexpected HTTP response");
            var buffer = new byte[65536];
            while (left > 0) {
                int n = input.Read(buffer, 0, (int)Math.Min(buffer.Length, left));
                if (n == 0) throw new EndOfStreamException();
                dest.Write(buffer, 0, n);
                left -= n;
            }
        }
    }
    static void Verify(byte[] hash, string signature, string message) {
        using (var key = new RSACng()) {
            key.ImportParameters(new RSAParameters {
                Modulus = Convert.FromBase64String(Config.Modulus),
                Exponent = Convert.FromBase64String(Config.Exponent)
            });
            Require(key.VerifyHash(hash, Convert.FromBase64String(signature),
                HashAlgorithmName.SHA256, RSASignaturePadding.Pss), message);
        }
    }
    static string[] Metadata() {
        var data = new MemoryStream();
        Fetch("manifest", data, 8192);
        string[] lines = Encoding.ASCII.GetString(data.ToArray()).Split('\n');
        Require(lines.Length == 2, "Invalid envelope");
        byte[] payload = Convert.FromBase64String(lines[0]);
        using (var sha = SHA256.Create())
            Verify(sha.ComputeHash(payload), lines[1], "Metadata signature rejected");
        var fields = Encoding.ASCII.GetString(payload).Split('|');
        Require(fields.Length == 6 && fields[0] == "Rei/b8/win-x64/dev/complete/162.0.2/v1"
                && Regex.IsMatch(fields[1], @"\A[0-9]{14}\z")
                && long.Parse(fields[1]) >= long.Parse(Config.Id)
                && long.Parse(fields[2]) > DateTimeOffset.UtcNow.ToUnixTimeSeconds()
                && long.Parse(fields[3]) > 0 && long.Parse(fields[3]) <= 536870912,
                "Incompatible, older or expired update");
        return fields;
    }
    static void Validate(Stream file, string[] meta) {
        Require(file.Length == long.Parse(meta[3]), "Wrong package size");
        using (var sha = SHA256.Create()) {
            byte[] digest = sha.ComputeHash(file);
            Verify(digest, meta[5], "Package signature rejected");
            Require(Hex(digest) == meta[4], "Package digest rejected");
        }
    }
    static string[] Check() {
        string partial = At("download.part");
        try {
            Report("Checking");
            var meta = Metadata();
            if (meta[1] == Config.Id) { Report("Up to date"); return null; }
            Report("Metadata verified");
            for (int attempt = 0; ; attempt++) {
                try {
                    using (var file = new FileStream(partial, FileMode.Create, FileAccess.ReadWrite,
                                                     FileShare.None)) {
                        Report("Downloading");
                        Fetch("complete.zip", file, long.Parse(meta[3]));
                        if (file.Length != long.Parse(meta[3])) throw new EndOfStreamException();
                        file.Position = 0;
                        Report("Verifying");
                        Validate(file, meta);
                    }
                    break;
                } catch (Exception e) {
                    if (attempt != 0 || !(e is IOException || e is WebException)) throw;
                    Report("Interrupted - retrying");
                    Thread.Sleep(1000);
                }
            }
            Report("Signature and SHA256 verified");
            File.Move(partial, At("staged.zip"));
            Report("Ready to restart");
            return meta;
        } catch (InvalidDataException e) { Report(e.Message); }
          catch (Exception e) { Report("Check failed " + e.GetType().Name); }
        finally { File.Delete(partial); }
        return null;
    }
    static void Install(string[] meta) {
        string target = At(meta[1]);
        Require(!Directory.Exists(target), "Occupied slot");
        Require(File.ReadAllText(At("current")) == Config.Id &&
                long.Parse(meta[2]) > DateTimeOffset.UtcNow.ToUnixTimeSeconds(), "Stale update");
        Report("Installing");
        Directory.CreateDirectory(target);
        try {
            using (var file = File.Open(At("staged.zip"), FileMode.Open, FileAccess.Read, FileShare.None)) {
                Validate(file, meta);
                file.Position = 0;
                using (var zip = new ZipArchive(file, ZipArchiveMode.Read)) {
                    foreach (var entry in zip.Entries) {
                        string path = Path.GetFullPath(Path.Combine(target, entry.FullName));
                        Require(path.StartsWith(target + "\\", StringComparison.OrdinalIgnoreCase)
                            && !entry.FullName.Contains(":"), "Invalid package path");
                        Directory.CreateDirectory(Path.GetDirectoryName(path));
                        entry.ExtractToFile(path, false);
                    }
                }
            }
            Require(Array.IndexOf(File.ReadAllLines(Path.Combine(target, "browser/application.ini")), "BuildID=" + meta[1]) >= 0 && File.Exists(Path.Combine(target, "ReiB8.exe")), "Wrong build");
            File.WriteAllText(At("next"), meta[1]);
            File.Replace(At("next"), At("current"), null);
        } catch {
            Directory.Delete(target, true);
            throw;
        }
    }
    static Process Launch() {
        var info = new ProcessStartInfo(Path.Combine(Slot, "rei.exe"),
            "-app \"" + Path.Combine(Slot, "browser/application.ini") +
            "\" -no-remote -profile \"" + At("profile") + "\"");
        info.UseShellExecute = false;
        info.WorkingDirectory = Slot;
        info.EnvironmentVariables["REI_B8_LAB"] = Root;
        if (Environment.GetEnvironmentVariable("REI_LAB_TEST") == "1")
            info.Arguments += " -headless --marionette --remote-allow-system-access";
        return Process.Start(info);
    }
    static int Main() {
        ServicePointManager.SecurityProtocol = SecurityProtocolType.Tls12;
        if (!String.Equals(Slot, At(Config.Id), StringComparison.OrdinalIgnoreCase)) return 2;
        string next = null;
        using (var guard = File.Open(At("lock"), FileMode.OpenOrCreate, FileAccess.Write, FileShare.None)) {
            if (File.ReadAllText(At("current")) != Config.Id) return 3;
            foreach (string name in new[]{"restart", "staged.zip", "download.part", "next", "status"})
                File.Delete(At(name));
            using (var browser = Launch()) {
                var check = Task.Run(() => Check());
                browser.WaitForExit();
                var meta = check.Result;
                if (meta != null && browser.ExitCode == 0 && File.Exists(At("restart")) &&
                    File.ReadAllText(At("restart")) == Config.Id) {
                    try {
                        Install(meta);
                        next = meta[1];
                    } catch (Exception e) {
                        Report("Installation failed " + e.GetType().Name);
                        using (var recovered = Launch()) recovered.WaitForExit();
                    }
                }
            }
            File.Delete(At("staged.zip"));
        }
        if (next != null) Process.Start(new ProcessStartInfo(Path.Combine(At(next), "ReiB8.exe")) {
            UseShellExecute = false, WorkingDirectory = At(next)
        });
        return 0;
    }
}
