# Reusable task prompts

Agent Prompts is an independent draft format for reusable task packages. Choose
a prompt, skill, or both based on purpose and ownership: both can contain
procedures and supporting files. Do not assume native discovery or automatic
execution in any client. Inspect existing capabilities before creating another.

For a prompt, consult the selected version of the Agent Prompts specification
and its prompt-creator skill when available; report unavailable sources and do
not invent their requirements. Keep the task and outcome clear, scale workflow,
verification, and communication to the task, and use observable decisions, not
private reasoning. Declare only needed arguments and capabilities. Every
declared argument needs a supplied string at render time. Each declared skill
or MCP reference must be named in an instruction explaining its role; say what
to do when it is unavailable. References do not install, invoke, or authorize.

Validate the package separately from capability availability, behavior, and
security. Use the explicit reference CLI or `skillkit prompt` with a trusted,
version-pinned validator. Do not infer runtime behavior from a passing check.
For realistic evaluation compare the original request and rendered prompt with
the same fixture and capabilities. Record actual outcomes, trace limitations,
and failed or unavailable checks; example results are not evaluation results.
