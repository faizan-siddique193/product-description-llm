#!/usr/bin/env bash
set -euo pipefail

# Convert a merged bfloat16 Hugging Face directory into GGUF (bf16 + Q4_K_M / Q5_K_M)
# using llama.cpp inside Colab or Kaggle.

MERGED_DIR="${1:-artifacts/merged-bf16}"
OUT_DIR="${2:-artifacts/gguf}"
MODEL_SLUG="${MODEL_SLUG:-qwen3-4b-amazon-appliances}"
QUANT_TYPES="${QUANT_TYPES:-Q4_K_M Q5_K_M}"
LLAMA_CPP_DIR="${LLAMA_CPP_DIR:-/tmp/llama.cpp}"
PUSH_TO_HUB="${PUSH_TO_HUB:-0}"
HF_GGUF_REPO="${HF_GGUF_REPO:-EngFaizan/qwen3-4b-amazon-appliances-gguf}"

if [ ! -d "${MERGED_DIR}" ]; then
  echo "Error: merged model directory '${MERGED_DIR}' not found." >&2
  exit 1
fi

mkdir -p "${OUT_DIR}"

if [ ! -d "${LLAMA_CPP_DIR}" ]; then
  echo "Cloning llama.cpp into ${LLAMA_CPP_DIR}..."
  git clone --depth 1 https://github.com/ggml-org/llama.cpp.git "${LLAMA_CPP_DIR}"
fi

echo "Installing llama.cpp conversion Python requirements..."
python3 -m pip install -q -r "${LLAMA_CPP_DIR}/requirements/requirements-convert_hf_to_gguf.txt"

if [ ! -x "${LLAMA_CPP_DIR}/build/bin/llama-quantize" ]; then
  echo "Building llama-quantize..."
  cmake -S "${LLAMA_CPP_DIR}" -B "${LLAMA_CPP_DIR}/build" -DGGML_NATIVE=OFF
  cmake --build "${LLAMA_CPP_DIR}/build" --target llama-quantize -j "$(nproc)"
fi

BF16_GGUF="${OUT_DIR}/${MODEL_SLUG}-bf16.gguf"
echo "Converting ${MERGED_DIR} -> ${BF16_GGUF}..."
python3 "${LLAMA_CPP_DIR}/convert_hf_to_gguf.py" \
  "${MERGED_DIR}" \
  --outfile "${BF16_GGUF}" \
  --outtype bf16

for QUANT in ${QUANT_TYPES}; do
  QUANT_LOWER="$(echo "${QUANT}" | tr '[:upper:]' '[:lower:]')"
  QUANT_OUT="${OUT_DIR}/${MODEL_SLUG}-${QUANT_LOWER}.gguf"
  echo "Quantizing ${BF16_GGUF} -> ${QUANT_OUT} (${QUANT})..."
  "${LLAMA_CPP_DIR}/build/bin/llama-quantize" "${BF16_GGUF}" "${QUANT_OUT}" "${QUANT}"
  ls -lh "${QUANT_OUT}"
done

if [ "${PUSH_TO_HUB}" = "1" ]; then
  if [ -z "${HF_TOKEN:-}" ]; then
    echo "Error: HF_TOKEN must be set when PUSH_TO_HUB=1." >&2
    exit 1
  fi
  echo "Uploading GGUF artifacts to ${HF_GGUF_REPO}..."
  python3 - <<PY
from huggingface_hub import HfApi
api = HfApi()
api.create_repo(repo_id="${HF_GGUF_REPO}", exist_ok=True)
api.upload_folder(
    folder_path="${OUT_DIR}",
    repo_id="${HF_GGUF_REPO}",
    repo_type="model",
    allow_patterns=["*.gguf"],
)
PY
fi

echo "GGUF conversion completed in ${OUT_DIR}."
