import os

from minios import probe, shell


def test_read_switches_own_process():
    result = probe._read_switches(os.getpid())
    assert result["voluntary"] >= 0
    assert result["nonvoluntary"] >= 0


def test_read_cpu_times_own_process():
    utime, stime = probe._read_cpu_times(os.getpid())
    assert utime >= 0
    assert stime >= 0


def test_save_system_info(tmp_path):
    path = tmp_path / "system.txt"
    probe._save_system_info(str(path))
    text = path.read_text()
    assert "$ uname -r" in text
    assert "$ ps -eo" in text


def test_probe_command_rejects_arguments(capsys):
    shell.execute("probe extra", {})
    assert "ERR 2: usage: probe" in capsys.readouterr().out


def test_launch_without_pin_runs_child():
    from minios.probe import _launch
    child = _launch("cpu", "pass", 0, pin=False)
    assert child["proc"].wait(timeout=10) == 0


def test_launch_with_batch_policy_runs_child():
    from minios.probe import _launch
    child = _launch("cpu", "pass", 0, pin=False, batch=True)
    assert child["proc"].wait(timeout=10) == 0
