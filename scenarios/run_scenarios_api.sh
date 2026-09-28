#!/bin/bash
# Scenario-twin experiment, hosted models. Needs the same API keys as the main
# runs (TOGETHER_API_KEY, and optionally OPENAI_API_KEY, ANTHROPIC_API_KEY,
# GOOGLE_API_KEY). Re-running any line fills in missing answers only.
# Use the same --max_tokens and provider settings as the main runs.
set -u
[ -f run_frontier.py ] || cp ../scripts/run_frontier.py .
[ -f grade_identifiability.py ] || cp ../scoring/grade_identifiability.py .
EVAL=eval_scenarios.jsonl
BUDGET=${BUDGET:-3000}

# The two open-weight models from Section 4 (about $3 together).
python3 run_frontier.py --provider together --model zai-org/GLM-5.2 --eval $EVAL --max_tokens $BUDGET --workers 8
python3 run_frontier.py --provider together --model deepseek-ai/DeepSeek-V4-Pro --eval $EVAL --max_tokens $BUDGET --workers 8

# Optional: the other four hosted models from Table 1 (about $27 together).
if [ "${ALL:-0}" = "1" ]; then
  python3 run_frontier.py --provider together --model moonshotai/Kimi-K2.6 --eval $EVAL --max_tokens $BUDGET --workers 8
  python3 run_frontier.py --provider openai --model gpt-5.5 --eval $EVAL --max_tokens $BUDGET --workers 8
  python3 run_frontier.py --provider anthropic --model claude-fable-5 --eval $EVAL --max_tokens $BUDGET --workers 8
  python3 run_frontier.py --provider google --model gemini-3.5-flash --eval $EVAL --max_tokens $BUDGET --workers 1 --sleep 4
fi
