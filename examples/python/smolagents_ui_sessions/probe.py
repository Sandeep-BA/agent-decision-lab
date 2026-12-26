"""Two browser sessions against one GradioUI on 127.0.0.1, with a scripted model. Author: Sandeep Belgavi.

No language model is called and share stays False, so no public link is created.
"""
import inspect
import json
import os
import re
import sys
import tempfile
import warnings
from pathlib import Path

os.environ.update(GRADIO_ANALYTICS_ENABLED="False", HF_HUB_OFFLINE="1")
warnings.filterwarnings("ignore")
import smolagents  # noqa: E402
from smolagents import ChatMessage, CodeAgent, GradioUI, LogLevel, MessageRole, Model  # noqa: E402


class Scripted(Model):
    """Repeats the tasks it was shown. A task 'run: CODE' becomes that code."""

    def __init__(self):
        super().__init__(model_id="scripted")
        self.seen = []

    def generate(self, messages, **kwargs):
        texts = [p["text"] for m in messages if str(getattr(m.role, "value", m.role)) == "user"
                 for p in (m.content if isinstance(m.content, list) else [{"type": "text", "text": m.content}]) if p.get("type") == "text"]
        tasks = [t.split("New task:\n")[-1].split("\nYou have been provided")[0].strip() for t in texts if "New task:" in t]
        self.seen.append(tasks)
        code = tasks[-1][5:] if tasks[-1].startswith("run: ") else f"final_answer({' | '.join(tasks)!r})"
        return ChatMessage(role=MessageRole.ASSISTANT, content=f"Thought: scripted\n<code>\n{code}\n</code>")


def main():
    from gradio_client import Client, handle_file

    out = {"version": smolagents.__version__, "share_default": inspect.signature(GradioUI.launch).parameters["share"].default}
    model = Scripted()
    agent = CodeAgent(tools=[], model=model, verbosity_level=LogLevel.OFF)
    agent.state["desk"] = "returns"
    with tempfile.TemporaryDirectory() as d:
        folder = Path(d) / "uploads"
        app = GradioUI(agent, file_upload_folder=str(folder)).create_app()
        _, url, _ = app.launch(share=False, prevent_thread_lock=True, quiet=True, server_name="127.0.0.1")
        first, second = (Client(url, verbose=False, download_files=False) for _ in range(2))

        def say(client, text, files=()):
            answer = client.predict({"text": text, "files": [handle_file(str(f)) for f in files]}, api_name="/_stream_response")
            return str(answer)

        say(first, "Refund CASE-2801 for Jenya")
        say(second, "Which case did we discuss?")
        out["tasks_shown_to_the_model_in_the_second_session"] = model.seen[-1]
        say(first, "run: secret='CASE-2801 approved'; final_answer('stored')")
        out["second_session_reads_the_variable"] = "CASE-2801 approved" in say(second, "run: final_answer(secret)")
        out["first_session_reads_the_variable"] = "CASE-2801 approved" in say(first, "run: final_answer(secret)")
        out["state_set_before_the_ui_is_visible"] = "answer:**\\nreturns" in say(first, "run: final_answer(desk)")
        for client, name in ((first, "A"), (second, "B")):
            source = Path(d) / name / "invoice.txt"
            source.parent.mkdir()
            source.write_text(name, encoding="utf-8")
            say(client, "see file", [source])
        out["uploads"] = [[re.sub(r"[0-9a-f]{32}", "<session>", p.relative_to(folder).as_posix()), p.read_text(encoding="utf-8")]
                          for p in sorted(folder.rglob("*")) if p.is_file()]
        out["steps_in_the_memory_of_the_original_agent"] = len(agent.memory.steps)
        app.close()
    custom = CodeAgent(tools=[], model=model, verbosity_level=LogLevel.OFF)
    custom.python_executor = object()
    for name, value in (("custom_executor", custom), ("factory", lambda: CodeAgent(tools=[], model=model))):
        try:
            GradioUI(value)
            out[name] = "accepted"
        except (ValueError, AttributeError) as e:
            out[name] = type(e).__name__
    out["uploads"].sort()
    path = sys.argv[1] if len(sys.argv) > 1 else "my_measured.json"
    Path(path).write_text(json.dumps(out, indent=1) + "\n", encoding="utf-8", newline="\n")
    print(json.dumps(out, indent=1))


if __name__ == "__main__":
    main()
