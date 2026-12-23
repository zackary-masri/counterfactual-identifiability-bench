#!/bin/bash
# One-time setup on a PACE login node. With the GT VPN on:
#   ssh <gt-username>@login-phoenix.pace.gatech.edu      (or login-ice...)
#   cd ~/scratch
#   git clone https://github.com/zackary-masri/counterfactual-identifiability-bench.git
#   cd counterfactual-identifiability-bench
#   bash pace/setup.sh
#
# Builds a Python environment with vLLM and the training libraries in
# ~/scratch/cfbench. Takes about 10-15 minutes, mostly the vLLM install.
# Safe to re-run.
set -euo pipefail
cd "$(dirname "$0")/.."
source pace/config.sh
mkdir -p "$WORK" "$HF_HOME"

# A recent Python from the module system (names differ a little across PACE
# clusters, so try a few).
module load python/3.12 2>/dev/null || module load python/3.11 2>/dev/null \
  || module load anaconda3 2>/dev/null || true
python3 --version

if [ ! -x "$VENV/bin/python" ]; then
  python3 -m venv "$VENV"
fi
source "$VENV/bin/activate"
pip install --upgrade pip
# Same vLLM version as the September runs. transformers is pinned because
# releases from 5.15 on make vLLM 0.24.0 fail to load Gemma 4
# (AmbiguousGlobalPerLayerAttributeError on head_dim; vLLM issue #51744), and
# kernels is pinned because releases from 0.15 on reject the kernel lookups
# that transformers 5.12.1 makes ("Either a revision or a version must be
# specified"), which stops vLLM before it starts.
pip install "vllm==0.24.0" "transformers==5.12.1" "kernels==0.14.1" requests hf_transfer peft datasets accelerate \
    sentencepiece tiktoken

# Secrets stay out of the repository. Gemma 4 needs a Hugging Face token whose
# account has accepted the model license.
if [ ! -f "$HOME/.cfbench_secrets" ]; then
  cat > "$HOME/.cfbench_secrets" <<'EOF'
export HF_TOKEN=paste_your_huggingface_token_here
# Only needed for the hosted models (run from your laptop or a login node):
# export TOGETHER_API_KEY=...
# export OPENAI_API_KEY=...
EOF
  chmod 600 "$HOME/.cfbench_secrets"
  echo
  echo ">>> Edit ~/.cfbench_secrets and paste your Hugging Face token."
fi

mkdir -p "$REPO/runs_revision" "$REPO/logs"
echo
echo "Setup done. Next: edit pace/config.sh (ACCOUNT from pace-quota), then"
echo "  cd $REPO && bash pace/submit_pilot.sh"
