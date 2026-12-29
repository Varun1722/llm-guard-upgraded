#!/bin/sh
# Speed per check in Linux containers with 4 CPUs: the official LLM Guard image against ours, one scanner per container.
#   sh bench/speed_docker.sh            all checks; on an idle machine, after `docker build -t betterguard:test deploy`
#   sh bench/speed_docker.sh new        only ours
#   sh bench/speed_docker.sh bits       the same models with 32 and with 8 bits
#   sh bench/speed_docker.sh threads    how the models should share the CPUs
R="docker run --rm --cpus 4 --memory 8g -v $PWD:/repo -w /repo -e PYTHONWARNINGS=ignore"
OLD="$R --entrypoint python laiyer/llm-guard-api:0.3.16"
NEW="$R -e BETTERGUARD_MODELS=/repo/deploy/models betterguard:test python"
run() { "$@" 2>&1 < /dev/null | grep -E '^\||ms$|Error|error:|Traceback' | cut -c1-300; }
case "$1" in
  bits) run $NEW bench/bits.py; exit;;
  threads) run $NEW bench/threads.py; exit;;
esac
while read -r s; do
  [ "$1" = new ] || { run $OLD bench/speed.py old "$s"; run $OLD bench/speed.py onnx "$s"; }
  run $NEW bench/speed.py new "$s"
done <<'LIST'
PromptInjection
PromptInjection (documents)
Anonymize
Toxicity
BanTopics
BanCompetitors
BanCode
Code
Gibberish
Language
Secrets
Bias
Relevance
MaliciousURLs
LanguageSame
FactualConsistency
NoRefusal
LIST
echo finished
