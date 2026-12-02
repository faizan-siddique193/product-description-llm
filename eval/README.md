# eval

`eval/results/<model_version>.json` schema, used by the Model page and by CI:

```json
{
  "model_version": "merged-bf16-2026-12",
  "runtime": "transformers",
  "n": 316,
  "decoding": {"mode": "greedy", "max_new_tokens": 256},
  "metrics": {"word_ground": 0.0, "num_ground": 0.0, "perfect_num_rate": 0.0, "rouge_l": 0.0, "copy_ratio": 0.0, "mean_words": 0.0},
  "samples": [
    {"id": "B074R45NMV", "input": {}, "reference": "", "output": "", "base_output": "", "metrics": {}, "verdict": "verified"}
  ]
}
```

`eval/baseline.json` holds the adapter numbers: word_ground 0.9486, num_ground 0.9951, perfect_num_rate 0.975, rouge_l 0.4651.
