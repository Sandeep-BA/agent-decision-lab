"""Compile and run the Java probes, then check their output. Author: Sandeep Belgavi."""
import re, shutil, subprocess, sys, tempfile
from pathlib import Path
HERE = Path(__file__).resolve().parent


def parse(text):
    return {k: v for k, v in re.findall(r"([a-z_.]+)=([^ \n]+)", text)}


def check(values):
    ms = lambda k: int(values[k])
    problems = []
    if ms("close_waits_for_slow_task_ms") < 800: problems.append("close returned before the slow task")
    if values.get("queued_tasks_completed") != "4" or ms("elapsed_ms") < 1200: problems.append("queued tasks were not all run")
    if ms("uninterruptible_task_close_ms") < 1150: problems.append("interrupt shortened close for a busy task")
    if not 250 <= ms("interruptible_task_close_ms") < 1000 or values.get("result") != "interrupted": problems.append("cooperative task was not cancelled")
    if ms("bounded_shutdown_ms") < 500 or values.get("clean") != "false": problems.append("bounded shutdown did not hit its deadline")
    if ms("delayed_close_ms") < 1500: problems.append("close did not wait for the delayed task")
    if ms("policy_false_close_ms") > 500 or ms("periodic_close_ms") > 500: problems.append("policy or periodic close waited")
    return problems


def run_live():
    if not shutil.which("javac"):
        return None
    with tempfile.TemporaryDirectory() as d:
        for name in ("CloseProbe.java", "SchedProbe.java"):
            shutil.copy(HERE / name, d)
        subprocess.run(["javac", "CloseProbe.java", "SchedProbe.java"], cwd=d, check=True)
        out = "".join(subprocess.run(["java", c], cwd=d, check=True, capture_output=True, text=True, timeout=60).stdout for c in ("CloseProbe", "SchedProbe"))
    return out


if __name__ == "__main__":
    out = run_live()
    if out is None:
        print("javac not found; checking recorded output instead")
        out = (HERE / "recorded-output.txt").read_text()
    print(out)
    problems = check(parse(out))
    print("problems:", problems or "none")
    sys.exit(1 if problems else 0)
