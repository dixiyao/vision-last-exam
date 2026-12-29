# AI usage disclosure

Dixi Yao proposed a chip-design task with a verifiable simulation result. OpenAI Codex developed the power meshes, voltage acquisition model and minimum-loss repair objective.
Codex also wrote the generator, instructions, reference solver and verifier,
ran the automated checks and drafted the submission text. The input media
are simulated. Ground truth comes from the recorded simulation state and
the specified calculations.

A separate GPT-6.3 Astra session received the public task inputs and wrote
a solver in one response. Its code ran offline without access to the
reference solution or grader. The [run record](astra63_running_log/README.md)
includes the prompt, output and score. This test supplied no reference labels.

The contributor is responsible for reviewing the task specification,
evidence, attribution and release terms before submission. Automated checks
do not establish human review or benchmark acceptance.
