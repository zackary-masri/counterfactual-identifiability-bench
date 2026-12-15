# PACE settings for the TMLR revision runs. The defaults are for ICE.
#
# ACCOUNT  Phoenix only: the charge account that `pace-quota` lists (it usually
#          looks like gts-<username>). Leave empty on ICE.
# QOS      Phoenix only: "inferno" (charged to ACCOUNT) or "embers" (free
#          backfill, can be stopped early). Leave empty on ICE.
# GPU      GPU type to request. One H200 (141 GB) or H100 (80 GB) holds any of
#          the local models. `sinfo -h -o "%G" | tr ',' '\n' | sort -u` lists
#          the types a cluster has.
ACCOUNT=""
QOS=""
GPU="H200"

# Clone the repository into scratch (home directories are small):
#   cd ~/scratch && git clone https://github.com/zackary-masri/counterfactual-identifiability-bench.git
# The Python environment and model weights also go in scratch.
REPO="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
WORK="$HOME/scratch/cfbench"
VENV="$WORK/venv"
export HF_HOME="$WORK/hf"
export HF_HUB_ENABLE_HF_TRANSFER=1

# Local models run on PACE. Qwen3.6 (an Alibaba product) is left out: Georgia's
# prohibited software and services standard bars Alibaba products and DeepSeek
# from state-owned systems, and the PACE login banner names both. Its July
# results on the original benchmark stay in the paper.
LOCAL_MODELS=(
  "google/gemma-4-31B-it"
  "nvidia/Nemotron-Cascade-2-30B-A3B"
  "openai/gpt-oss-20b"
)

# Extra sbatch flags built from the settings above.
sbatch_flags () {
  local f=(--gres="gpu:${GPU}:1")
  [ -n "$ACCOUNT" ] && f+=(-A "$ACCOUNT")
  [ -n "$QOS" ] && f+=(-q "$QOS")
  echo "${f[@]}"
}
