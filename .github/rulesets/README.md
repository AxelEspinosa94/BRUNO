# Rulesets

By definition Github doesn't apply rulesets from the repo (once uploaded). The real configuration lives in Settings, so the JSON can be outdated by any change in the UI.

To avoid it run this code 

```bash
for f in main qa dev tags; do
  gh api -X POST repos/AxelEspinosa94/BRUNO/rulesets --input ".github/rulesets/$f.json"
done
```

When you change a rule, change it in the JSON file first, then send it through a PR and then apply it.
