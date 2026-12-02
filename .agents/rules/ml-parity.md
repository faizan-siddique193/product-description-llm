# Model parity rule

The adapter was trained on one system prompt and one field layout from packages/ml (config.py and formatting.py). Any drift silently hurts grounding.

- Build prompts only with `build_messages(product)`. Pass the messages list to the tokenizer chat template inside services/inference. The API never builds prompt strings and never sends them.
- The ProductInput schema mirrors the model fields: title, brand, product_type, part_number, model_number, material, color, specs_text, features, description (always empty at inference).
- Normalize inputs with the same cleaning and extraction functions used in training. Import them from packages/ml.
- Decoding defaults: greedy, max_new_tokens 256. The varied mode uses temperature 0.3, top_p 0.9.
- Training capped sequences at 1024 tokens. Truncate features to fit before generation, never after.
- Inputs outside the training distribution (title under 4 words, fewer than 2 features, non-appliance category) are allowed but must carry a readiness warning in the UI.
- Golden test: for 20 fixture products, the rendered prompt in services/inference equals render_chat_example output from packages/ml. Never edit the fixtures to make the test pass.
- Model version is a string like `merged-bf16-2026-12` stored on every generation. Changing the served model requires re-running the full 316-row eval and committing the results to eval/results/.
