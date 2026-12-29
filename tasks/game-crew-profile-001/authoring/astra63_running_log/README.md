# GPT-6.3 Astra trial

| Field | Recorded value |
|---|---|
| Task | game-crew-profile-001 |
| Model | gpt-6.3-astra, medium |
| Reasoning summaries | Disabled |
| Web search | Disabled |
| Program execution | Offline Docker, 4 CPUs, 8 GiB, 120 s |
| CLI token count | 10,271 |
| Binary reward | 1 |

This is the recorded single-response programming trial. Model inference
required connectivity. No tools, ground truth or verifier feedback were
given to the model. Video frames 0, 5, 9, 15, 28, 48, 61 and 80 in order. The program had the full video at runtime.

The CLI log combines stdout and stderr and may repeat the final program.
Only the working directory and session identifier were redacted. Image
attachments are represented by the input files and frame indices. The
model output is preserved in candidate.py. The verifier's report and
reward are independent of the CLI log. A missing submission means the
program wrote no answer. Raw programs are evidence, not trusted scripts.

To rescore a saved submission from the task root, run

```bash
log=authoring/astra63_running_log
python3 -I tests/evaluate.py "$log/submission.json" /tmp/vle-score.txt /tmp/vle-details.json
cat /tmp/vle-details.json
```
