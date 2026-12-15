# PACE settings for the TMLR revision runs. Edit the first three lines once.
#
# ACCOUNT  Phoenix charge account. Run `pace-quota` on a login node and copy the
#          account name it lists (it usually looks like gts-<username>). Leave it
#          empty on ICE, which has no charge accounts.
# QOS      Phoenix: "inferno" (charged to ACCOUNT, not preempted) or "embers"
#          (free backfill; jobs can be stopped early and are resumable).
#          ICE: leave empty unless your course says otherwise.
# GPU      GPU type to request. One H200 (141 GB) or H100 (80 GB) holds any of
#          the four local models.
ACCOUNT=""
QOS="inferno"
GPU="H200"

# Clone the repository into scratch (home directories are small):
#   cd ~/scratch && git clone https://github.com/zackary-masri/counterfactual-identifiability-bench.git
# The Python environment and model weights also go in scratch.
REPO="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
WORK="$HOME/scratch/cfbench"
VENV="$WORK/venv"
export HF_HOME="$WORK/hf"
export HF_HUB_ENABLE_HF_TRANSFER=1

# The four local models of the paper.
LOCAL_MODELS=(
  "google/gemma-4-31B-it"
  "Qwen/Qwen3.6-35B-A3B"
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
