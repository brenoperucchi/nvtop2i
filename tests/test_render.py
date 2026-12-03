import pytest

from nvtop2i import tui
from nvtop2i.tui_state import History, UIState


def gpu(i, name, util, mem_used, mem_total, temp, procs=(), **extra):
    g = {
        "index": i, "name": name,
        "memory_total_mb": mem_total, "memory_used_mb": mem_used,
        "memory_free_mb": mem_total - mem_used,
        "memory_usage_pct": round(mem_used / mem_total * 100, 1),
        "gpu_utilization_pct": util, "temperature_c": temp,
        "clock_gr_mhz": 1230, "clock_mem_mhz": 810, "fan_pct": 45,
        "power_w": 47, "power_limit_w": 300, "pcie_gen": 2, "pcie_width": 8,
        "pcie_rx_mbs": 5.4, "pcie_tx_mbs": 2.0, "processes": list(procs),
    }
    g.update(extra)
    return g


def proc(pid, user, cmd, mem, sm=None, t="G"):
    return {"pid": pid, "user": user, "command": cmd, "gpu_memory_mb": mem,
            "sm_pct": sm, "type": t}


def results():
    return [
        {"alias": "localhost", "status": "ok", "is_local": True, "gpus": [
            gpu(0, "NVIDIA GeForce RTX 3080 Ti", 37, 3611, 12288, 45,
                [proc(3093, "brenoperucchi", "Hyprland", 515, 35)]),
            gpu(1, "NVIDIA GeForce RTX 4090", 0, 402, 24564, 36)]},
        {"alias": "ryzen9", "status": "ok", "gpus": [
            gpu(0, "NVIDIA GeForce RTX 5090", 69, 31948, 32607, 45,
                [proc(41200, "wsl", "ollama", 31744, 69, "C")])]},
        {"alias": "ks3", "status": "error", "error": "ssh: Permission denied (publickey)",
         "gpus": []},
        {"alias": "ks2", "status": "no_gpu", "error": None, "gpus": []},
    ]


def _procs_state(n=2):
    st = UIState(n)
    st.view = "procs"
    return st


def render(res, w, h, compact=False, state=None, history=None):
    st = state or _procs_state(2)
    st.compact = compact
    hist = history or History()
    for _ in range(5):
        hist.record(res)
    screen = tui.build_screen(res, hist, st, w, h, {"last_update": 1_700_000_000.0})
    text = ["".join(t for t, _ in line) for line in screen.lines]
    return screen, text


@pytest.mark.parametrize("w,h", [(160, 50), (120, 40), (100, 30), (80, 24), (60, 20), (40, 12), (20, 6)])
def test_no_line_overflows_and_height_is_exact(w, h):
    screen, text = render(results(), w, h)
    assert len(text) == h
    assert all(len(line) <= w - 1 for line in text), [l for l in text if len(l) > w - 1]


def test_full_view_matches_mockup_a():
    screen, text = render(results(), 160, 60)
    joined = "\n".join(text)
    assert not screen.compact
    assert "4 GPUs on 4 hosts" not in joined and "3 GPUs on 4 hosts" in joined
    assert "▾ localhost [Local]" in joined
    assert "Device 0 [NVIDIA GeForce RTX 3080 Ti]" in joined
    assert "PCIe GEN 2@ 8x" in joined and "RX: 5.4 MB/s" in joined
    assert "GPU 1230MHz  MEM 810MHz   TEMP 45\u00b0C  FAN 45%  POW 47 / 300 W" in joined
    assert "TEMP 45°C" in joined and "FAN 45%" in joined and "POW 47 / 300 W" in joined
    assert "GPU[" in joined and "MEM[" in joined and "37%" in joined
    assert "3.526Gi/12.000Gi" in joined
    assert "hist GPU" in joined and "TEMP" in joined
    assert "ryzen9 [Online]" in joined
    # mockup C
    assert "ks3 [Offline]  ssh: Permission denied (publickey)" in joined
    assert "ks2 [No GPU]" in joined
    # process table
    assert "┌" in joined and "COMMAND" in joined
    assert "ollama" in joined and "31.0GiB" in joined and "Hyprland" in joined
    # footer
    assert "h Hosts" in text[-1] and "q Quit" in text[-1]


def test_compact_view_matches_mockup_b():
    screen, text = render(results(), 120, 30, compact=True)
    joined = "\n".join(text)
    assert screen.compact
    assert "Device 0" not in joined          # no per-GPU header
    assert "localhost  0 3080 Ti" in joined
    assert "ryzen9     0 5090" in joined
    assert "[Offline]" in joined and "[No GPU]" in joined


def test_narrow_terminal_falls_back_to_compact():
    screen, _ = render(results(), 80, 24)
    assert screen.compact


def test_tall_content_falls_back_to_compact():
    screen, text = render(results(), 160, 24)
    assert screen.compact
    assert "COMMAND" in "\n".join(text)  # the table still fits


def test_gpu_without_extra_fields_uses_simple_line():
    # MetaX / TPU entries only have the old keys
    old = {"index": 0, "name": "MetaX C500", "memory_total_mb": 65536,
           "memory_used_mb": 858, "memory_usage_pct": 1.3,
           "gpu_utilization_pct": 0, "temperature_c": 36, "processes": []}
    res = [{"alias": "mx1", "status": "ok", "gpus": [old]}]
    screen, text = render(res, 160, 30)
    joined = "\n".join(text)
    assert "MetaX C500" in joined and "Device 0" not in joined


def test_missing_values_show_dashes():
    res = [{"alias": "wsl", "status": "ok", "gpus": [
        gpu(0, "NVIDIA GeForce RTX 5090", 3, 100, 32607, 42, fan_pct=None,
            power_w=None, power_limit_w=None, pcie_gen=None, pcie_width=None,
            pcie_rx_mbs=None, pcie_tx_mbs=None, clock_gr_mhz=None, clock_mem_mhz=None)]}]
    _, text = render(res, 160, 30)
    joined = "\n".join(text)
    assert "PCIe --" in joined and "RX: --" in joined and "FAN --" in joined
    assert "POW -- / -- W" in joined


def test_collapsed_host_hides_gpus_and_shows_arrow():
    st = _procs_state(2)
    st.collapsed.add("localhost")
    _, text = render(results(), 160, 60, state=st)
    joined = "\n".join(text)
    assert "▸ localhost" in joined and "RTX 3080 Ti]" not in joined
    assert "Hyprland" not in joined   # its processes leave the table too


def test_filter_and_sort_reach_the_table_and_footer():
    st = _procs_state(2)
    st.filter_text = "ollama"
    _, text = render(results(), 160, 60, state=st)
    joined = "\n".join(text)
    assert "ollama" in joined and "Hyprland" not in joined
    assert "f Filter:ollama" in text[-1]
    st.filtering = True
    _, text = render(results(), 160, 60, state=st)
    assert text[-1].startswith(" Filter: ollama_")


def test_empty_results_show_waiting():
    _, text = render([], 80, 10)
    assert "Waiting for data" in "\n".join(text)


def test_usage_and_temperature_thresholds():
    assert [tui._usage_role(v) for v in (0, 49.9, 50, 80, 80.1, 100)] == \
        ["green", "green", "yellow", "yellow", "red", "red"]
    assert [tui._temp_role(v) for v in (30, 59, 60, 80, 81)] == \
        ["green", "green", "yellow", "yellow", "red"]


def test_bar_has_label_inside_and_right_aligned():
    segs = tui._bar_segs("GPU", 37, 30, "37%", "green")
    text = "".join(t for t, _ in segs)
    assert text.startswith("GPU[") and text.endswith("37%]")
    assert text.count("|") == int(0.37 * 30)
    assert len(text) == 4 + 30 + 1
    full = "".join(t for t, _ in tui._bar_segs("MEM", 100, 20, "31.2Gi/31.8Gi", "red"))
    assert "31.2Gi/31.8Gi" in full and len(full) == 4 + 20 + 1


def test_selected_row_scrolls_into_view():
    procs = [proc(i, "u", f"cmd{i}", 100 + i, i) for i in range(1, 40)]
    res = [{"alias": "h", "status": "ok", "gpus": [gpu(0, "NVIDIA X", 1, 1, 2, 3, procs)]}]
    st = _procs_state(2)
    st.sort_key = "pid"
    st.proc_index = 35
    _, text = render(res, 100, 20, state=st)
    assert "cmd36" in "\n".join(text)
    assert "cmd1 " not in "\n".join(text)


def test_key_handling():
    import curses
    st = _procs_state(2)
    st.host_aliases = ["a", "b", "c"]
    scr = tui.Screen([], 3, [{"host": "a", "gpu": 0, "pid": p} for p in (1, 2, 3, 4)], False)
    assert tui._handle_key(curses.KEY_F8, st, scr) is None and st.compact
    tui._handle_key(curses.KEY_F3, st, scr)
    assert st.sort_key != "mem"
    tui._handle_key(curses.KEY_RIGHT, st, scr)
    tui._handle_key(curses.KEY_F2, st, scr)
    assert st.collapsed == {"b"}
    tui._handle_key(curses.KEY_DOWN, st, scr)
    assert st.proc_index == 1
    assert tui._handle_key(curses.KEY_F6, st, scr) == "interval" and st.refresh_interval == 5
    assert tui._handle_key(ord("r"), st, scr) == "refresh"
    assert tui._handle_key(curses.KEY_F10, st, scr) == "quit"
    tui._handle_key(curses.KEY_F4, st, scr)
    for ch in "gp":
        tui._handle_key(ord(ch), st, scr)
    tui._handle_key(127, st, scr)
    assert st.filtering and st.filter_text == "g"
    assert tui._handle_key(ord("q"), st, scr) is None and st.filter_text == "gq"
    tui._handle_key(10, st, scr)
    assert not st.filtering and st.filter_text == "gq"
    tui._handle_key(curses.KEY_F4, st, scr)
    tui._handle_key(27, st, scr)
    assert not st.filtering and st.filter_text == ""


def test_host_without_recent_update_is_marked_stale():
    res = results()
    res[0]["age_s"] = 45.0     # interval 2 s: stale after max(10, 6) s
    res[1]["age_s"] = 1.0
    _, text = render(res, 160, 60)
    joined = "\n".join(text)
    assert "localhost [Local]  no update for 45s" in joined
    assert "ryzen9 [Online]  no update" not in joined


def test_init_attrs_without_color_support(monkeypatch):
    import curses
    monkeypatch.setattr(curses, "has_colors", lambda: False)
    attrs = tui._init_attrs()          # must not touch start_color/init_pair
    assert attrs["green"] == 0 and attrs["badge_off"] == curses.A_BOLD
    assert attrs["dim"] == curses.A_DIM and attrs["sel"] == curses.A_REVERSE


def test_init_attrs_when_default_colors_are_unsupported(monkeypatch):
    import curses
    calls = []
    monkeypatch.setattr(curses, "has_colors", lambda: True)
    monkeypatch.setattr(curses, "start_color", lambda: None)
    monkeypatch.setattr(curses, "COLORS", 8, raising=False)

    def no_default():
        raise curses.error("ERR")
    monkeypatch.setattr(curses, "use_default_colors", no_default)
    monkeypatch.setattr(curses, "init_pair", lambda n, fg, bg: calls.append((n, bg)))
    monkeypatch.setattr(curses, "color_pair", lambda n: n << 8)
    attrs = tui._init_attrs()
    assert all(bg == curses.COLOR_BLACK for _, bg in calls) and len(calls) == 8
    assert attrs["green"] == 1 << 8


def test_connecting_host_gets_a_badge_and_never_looks_stale():
    res = results() + [{"alias": "slow", "status": "connecting", "error": None,
                        "gpus": [], "age_s": 120.0}]
    _, text = render(res, 160, 60)
    joined = "\n".join(text)
    assert "slow [Connecting]" in joined and "no update" not in joined


def test_narrow_table_drops_user_and_type_to_keep_the_command_readable():
    _, wide = render(results(), 160, 60)
    assert any("USER" in l and "TYPE" in l for l in wide)
    _, narrow = render(results(), 60, 24)
    header = next(l for l in narrow if "COMMAND" in l)
    assert "USER" not in header and "TYPE" not in header
    row = next(l for l in narrow if "ollama" in l)
    assert "ollama" in row and "31.0GiB" in row


def test_f6_goes_to_the_next_larger_interval_even_from_an_odd_value():
    import curses
    scr = tui.Screen([], 1, [], False)
    st = _procs_state(3)
    tui._handle_key(curses.KEY_F6, st, scr)
    assert st.refresh_interval == 5
    st.refresh_interval = 30
    tui._handle_key(curses.KEY_F6, st, scr)
    assert st.refresh_interval == 1


def test_compact_view_keeps_a_collapsed_host_visible_and_marks_the_selected_one():
    st = _procs_state(2)
    st.collapsed.add("ryzen9")
    screen, text = render(results(), 120, 30, compact=True, state=st)
    joined = "\n".join(text)
    assert screen.compact
    assert "\u25b8 ryzen9 [Online]" in joined          # folded, but still listed
    assert "ryzen9     0 5090" not in joined
    # the selected host (first one) is drawn with its own role in the rows
    sel_roles = [(t, r) for line in screen.lines for t, r in line if r == "host_sel"]
    assert sel_roles and sel_roles[0][0].strip() == "localhost"


def test_graph_view_is_default_and_draws_boxes_instead_of_the_table():
    st = UIState(2)
    assert st.view == "graph"
    _, text = render(results(), 120, 40, state=st)
    assert any("GPU0 %" in l for l in text) and any("GPU0 mem%" in l for l in text)
    assert any(l.lstrip().startswith("┌─") for l in text)
    assert not any("COMMAND" in l for l in text)
    assert any("v Processes" in l for l in text)


def test_f9_toggles_between_graph_and_process_table():
    import curses
    st = UIState(2)
    scr = tui.Screen([], 0, [], False)
    tui._handle_key(curses.KEY_F9, st, scr)
    assert st.view == "procs"
    _, text = render(results(), 120, 40, state=st)
    assert any("COMMAND" in l for l in text)
    tui._handle_key(curses.KEY_F9, st, scr)
    assert st.view == "graph"
    tui._handle_key(curses.KEY_F3, st, scr)
    assert st.sort_key == "mem"   # F3 does nothing in the graph view


def test_step_line_draws_levels_and_corners_like_nvtop():
    from nvtop2i.chart import step_cells
    # 0% for the first half of the window, then 100%
    samples = [(0, 0.0), (30, 100.0)]
    g = step_cells(samples, now=60, cols=7, rows=3, window=60)
    flat = ["".join(r) for r in g]
    assert flat[2].startswith("───") and flat[2].count("┘") == 1   # bottom level ends in a riser
    assert "┌" in flat[0] and flat[0].endswith("──")                # top level continues right
    assert "│" in flat[1]


def test_old_samples_leave_a_gap_instead_of_a_flat_line():
    from nvtop2i.chart import step_cells
    g = step_cells([(0, 50.0)], now=60, cols=5, rows=3, window=60, hold=5)
    assert "".join(g[1]).strip() == "─"   # only the first column is inside the hold time


def test_chart_has_nvtop_axes_and_legend_inside_the_box():
    _, text = render(results(), 120, 44, state=UIState(2))
    box = [l for l in text if "│" in l or l.lstrip().startswith(("┌", "└"))]
    joined = "\n".join(box)
    assert "100" in joined and " 75" in joined and " 25" in joined
    assert "59s" in joined and "44s" in joined and "0s" in joined
    assert any("GPU0 %" in l and l.count("│") == 2 for l in box)


def test_two_series_on_the_same_level_both_show():
    from nvtop2i.chart import overlay, step_cells
    gpu = step_cells([(0, 20.0)], now=10, cols=6, rows=3, window=10)
    mem = step_cells([(0, 20.0)], now=10, cols=6, rows=3, window=10)
    owners = {o for ch, o in overlay([gpu, mem])[2]}
    assert owners == {0, 1}


def test_offline_host_shows_attempt_number_and_countdown():
    host = {"alias": "ryzen9", "status": "error", "error": "Connection timed out",
            "gpus": [], "fails": 3, "retry_in": 8, "age_s": 3}
    line = "".join(t for t, _ in tui._host_header(host, False, False, 120))
    assert "Connection timed out  retry #3 in 5s" in line


def test_footer_names_the_view_that_v_switches_to():
    st = UIState(2)
    _, text = render(results(), 120, 40, state=st)
    assert any("v Processes" in l for l in text) and not any("v View Graph" in l for l in text)
    st.view = "procs"
    _, text = render(results(), 120, 40, state=st)
    assert any("v View Graph" in l for l in text) and not any("v Processes" in l for l in text)


SYS = {"cpu_pct": 12.0, "cpu_temp_c": 48.0, "load1": 0.8, "cores": 16,
       "mem_total_mb": 64000, "mem_used_mb": 32000, "mem_pct": 50}


def _with_sys():
    res = results()
    res[0]["sys"] = dict(SYS)
    return res


def test_cpu_line_sits_under_the_host_and_can_be_switched_off():
    st = UIState(2)
    _, text = render(_with_sys(), 120, 60, state=st)
    i = next(k for k, l in enumerate(text) if "localhost [Local]" in l)
    assert "CPU 48°C  LOAD 0.8" in text[i + 1]
    assert "CPU[" in text[i + 1] and "12%]" in text[i + 1] and "MEM[" in text[i + 1]
    assert "31.2Gi/62.5Gi" in text[i + 1]
    st.show_cpu = False
    _, text = render(_with_sys(), 120, 60, state=st)
    assert not any("CPU[" in l for l in text)


def test_cpu_line_is_left_out_without_data_and_in_compact_view():
    _, text = render(results(), 120, 60)
    assert not any("CPU[" in l for l in text)
    _, text = render(_with_sys(), 120, 60, compact=True)
    assert not any("CPU[" in l for l in text)


def test_chart_has_a_temperature_line_when_enabled_and_t_toggles_it():
    import curses
    st = UIState(2)
    assert st.chart_temp
    _, text = render(results(), 120, 60, state=st)
    assert any("GPU0 temp" in l for l in text)
    assert tui._handle_key(ord("t"), st, tui.Screen([], 0, [], False)) is None
    assert not st.chart_temp
    _, text = render(results(), 120, 60, state=st)
    assert not any("temp C" in l for l in text) and any("GPU0 mem%" in l for l in text)


def test_gpu_in_fault_shows_the_reason_instead_of_empty_fields():
    g = gpu(0, "NVIDIA GeForce RTX 5090", 0, 30264, 32607, 47,
            fault="GPU requires reset", clock_gr_mhz=None, clock_mem_mhz=None,
            fan_pct=None, power_w=None, power_limit_w=None)
    lines = tui._gpu_full("debian", g, History(), 120)
    text = "\n".join("".join(t for t, _ in line) for line in lines)
    assert "GPU requires reset" in text
    roles = [r for line in lines for t, r in line if "GPU requires reset" in t]
    assert roles and roles[0] == "red"
    compact = tui._gpu_compact("debian", g, History(), 120, 8)
    assert "reset" in "".join(t for t, _ in compact).lower()


def _text(lines):
    return "\n".join("".join(t for t, _ in line) for line in lines)


def test_gpu_in_fault_has_no_zero_percent_bar_and_charts_do_not_break():
    g = gpu(0, "NVIDIA GeForce RTX 5090", None, 30264, 32607, 47,
            fault="GPU requires reset")
    h = History()
    h.record_host({"alias": "debian", "status": "ok", "gpus": [g]})
    lines = tui._gpu_full("debian", g, h, 120)
    bar = [l for l in lines if "".join(t for t, _ in l).lstrip().startswith("GPU[")][0]
    assert "0%" not in "".join(t for t, _ in bar).split("MEM[")[0]
    assert "--" in "".join(t for t, _ in bar).split("MEM[")[0]
    assert tui._gpu_full("debian", g, h, 120, chart_h=8)        # chart with None samples


def test_no_reading_from_driver_is_yellow_and_a_reset_is_red():
    base = dict(clock_gr_mhz=None, clock_mem_mhz=None, fan_pct=None,
                power_w=None, power_limit_w=None)
    soft = gpu(0, "N", None, 100, 200, 47, fault="no reading from driver", **base)
    hard = gpu(0, "N", None, 100, 200, 47, fault="GPU requires reset", **base)
    role = lambda g: [r for l in tui._gpu_full("a", g, History(), 120)   # noqa: E731
                      for t, r in l if t.startswith("! ")][0]
    assert role(soft) == "yellow" and role(hard) == "red"


def _history_with_samples(last_age, step=5, now=1_000_000.0):
    """GPU samples `step` seconds apart, the newest one `last_age` seconds old."""
    from collections import deque
    h = History()
    with h._lock:
        s = h._series.setdefault(("a", 0), {n: deque(maxlen=60) for n in ("gpu", "mem", "temp", "t")})
        for k, v in enumerate([10, 40, 90, 30, 60]):
            s["t"].append(now - last_age - (4 - k) * step)
            s["gpu"].append(v); s["mem"].append(50); s["temp"].append(45)
    return h


def _chart_at(h, t, monkeypatch, interval=5):
    monkeypatch.setattr(tui.time, "time", lambda: t)
    return _text(tui._chart(h, "a", 0, 80, 8, interval))


def test_chart_only_moves_when_a_new_sample_arrives(monkeypatch):
    # data every 5 s: the chart must not slide in between (it used to move
    # every repaint, which looked like a refresh much faster than the interval)
    now = 1_000_000.0
    h = _history_with_samples(last_age=2, now=now)
    assert _chart_at(h, now, monkeypatch) == _chart_at(h, now + 1, monkeypatch)
    assert _chart_at(h, now, monkeypatch) == _chart_at(h, now + 3, monkeypatch)


def test_chart_of_a_host_that_stopped_answering_does_not_stay_frozen(monkeypatch):
    now = 1_000_000.0
    stale = _history_with_samples(last_age=120, now=now)
    empty = History()
    assert _chart_at(stale, now, monkeypatch) == _chart_at(empty, now, monkeypatch)


def _temp_only_history(temps, now, step=1):
    from collections import deque
    h = History()
    with h._lock:
        s = h._series.setdefault(("a", 0), {n: deque(maxlen=120) for n in ("gpu", "mem", "temp", "t")})
        for k, v in enumerate(temps):
            s["t"].append(now - (len(temps) - 1 - k) * step)
            s["gpu"].append(None); s["mem"].append(None); s["temp"].append(v)
    return h


def test_temperature_line_shows_a_52_to_58_swing(monkeypatch):
    # on the fixed 0-100 axis a 6 degree swing filled one row and looked flat
    now = 1_000_000.0
    temps = [52 + 6 * ((i // 10) % 2) for i in range(60)]   # 52..58 in a 60 s window
    h = _temp_only_history(temps, now)
    monkeypatch.setattr(tui.time, "time", lambda: now)
    lines = tui._chart(h, "a", 0, 80, 10, 1, temp=True, temp_scale="auto")
    body = lines[1:-1]
    used = [i for i, ln in enumerate(body) if any(c in "─│┌┐└┘" for c in "".join(t for t, _ in ln)[5:-1])]
    assert len(used) >= 4
    assert "temp 50-60C" in _text(lines)   # axis limits are shown


def test_temperature_axis_is_fixed_by_default_and_a_switches_it(monkeypatch):
    now = 1_000_000.0
    h = _temp_only_history([52 + 6 * ((i // 10) % 2) for i in range(60)], now)
    monkeypatch.setattr(tui.time, "time", lambda: now)
    assert "temp 30-90C (fixed)" in _text(tui._chart(h, "a", 0, 80, 10, 1, temp=True))
    st = UIState(2)
    assert st.temp_scale == "fixed"
    tui._handle_key(ord("a"), st, tui.Screen([], 0, [], False))
    assert st.temp_scale == "auto"
    tui._handle_key(ord("a"), st, tui.Screen([], 0, [], False))
    assert st.temp_scale == "fixed"


def test_board_label_is_shown_next_to_the_gpu_name_and_absent_when_unknown():
    res = [{"alias": "h", "status": "ok", "is_local": False, "gpus": [
        gpu(0, "NVIDIA GeForce RTX 5090", 100, 3000, 32607, 45, board="ASUS ROG Astral OC"),
        gpu(1, "NVIDIA GeForce RTX 3080 Ti", 10, 3000, 12288, 45)]}]
    _, text = render(res, 140, 60)
    line0 = next(l for l in text if "Device 0" in l)
    line1 = next(l for l in text if "Device 1" in l)
    assert "[NVIDIA GeForce RTX 5090] ASUS ROG Astral OC" in line0
    assert "ASUS" not in line1
