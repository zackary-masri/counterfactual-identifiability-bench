# PACE settings for the TMLR revision runs. The defaults are for ICE.
#
# ACCOUNT  Phoenix only: the charge account that `pace-quota` lists (it usually
#          looks like gts-<username>). Leave empty on ICE.
# QOS      Phoenix only: "inferno" (charged to ACCOUNT) or "embers" (free
#          backfill, can be stopped early). Leave empty on ICE.
# GPU, FEATURE  GPU for the evaluation jobs. An 80 GB A100 holds any of the
#          local models (Gemma 4 31B needs about 62 GB), and on ICE these start
#          sooner than H100s or H200s. FEATURE keeps jobs off 40 GB A100s.
#          `sinfo -h -o "%G" | tr ',' '\n' | sort -u` lists a cluster's GPU types.
# PARTITION  Partition for the evaluation jobs. On ICE the 80 GB A100s are in
#          coc-gpu; without it, Slurm also weighs ice-gpu, which has none, and
#          the jobs can sit as BadConstraints. Leave empty on Phoenix.
# RQ4_GPU, RQ4_FEATURE, RQ4_PARTITION  GPU for fine-tuning. LoRA on Gemma 4 31B
#          in bf16 needs more headroom than 80 GB, so these jobs ask for an H200
#          and let Slurm pick the partition.
ACCOUNT=""
QOS=""
GPU="a100"
FEATURE="A100-80GB"
PARTITION="coc-gpu"
RQ4_GPU="H200"
RQ4_FEATURE=""
RQ4_PARTITION=""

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
#   sbatch_flags                                                  evaluation GPU
#   sbatch_flags "$RQ4_GPU" "$RQ4_FEATURE" "$RQ4_PARTITION"       fine-tuning GPU
sbatch_flags () {
  local gpu="${1-$GPU}" feature="${2-$FEATURE}" partition="${3-$PARTITION}"
  local f=(--gres="gpu:${gpu}:1")
  [ -n "$feature" ] && f+=(-C "$feature")
  [ -n "$partition" ] && f+=(-p "$partition")
  [ -n "$ACCOUNT" ] && f+=(-A "$ACCOUNT")
  [ -n "$QOS" ] && f+=(-q "$QOS")
  echo "${f[@]}"
}
