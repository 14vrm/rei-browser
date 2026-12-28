# b7 workspace measurements

Baseline source is [bab7bfd5f1b131bbd4262b7d38457913110c4b30](https://github.com/14vrm/rei-browser/commit/bab7bfd5f1b131bbd4262b7d38457913110c4b30). Preserve that tree with git archive. The earlier [compiled Windows ThinLTO control](https://github.com/14vrm/rei-browser/actions/runs/52285106429) uses 42560a6 and identical browser sources. The intervening commit changes compiler defaults, automation, packaging and documentation only. Use release, cross-language ThinLTO and no PGO on both sides. Keep mounted development overlays distinct from compiled comparisons.
