"""Single source of truth for the whole window.

Every surface (left phase map, header counter, sub-step grid, single progress bar and the
reminder card) renders from this one object; nothing counts steps on its own."""

PHASES = ["prepare", "build", "dfu", "flash", "boot"]
CELL_TODO, CELL_RUN, CELL_WAIT, CELL_DONE, CELL_ERR = "todo", "run", "wait", "done", "err"


class State:
    def __init__(self):
        self._subs = []
        self.screen = "gate"      # gate | picker | device | settings
        self.device_key = None
        self.lang = "vi"
        self.steps = []           # [{"key", "label", "phase", "status", "purpose"}]
        self.flow = None          # flow id or None
        self.active = None        # index of the running step
        self.mode = "idle"        # idle | run | wait | err | done
        self.title = ""
        self.sub = ""
        self.pct = None           # measured percent or None (never faked)
        self.pct_label = ""
        self.stop_label = None    # Stop button text; None hides the button
        self.ready = False
        self.details_open = False

    # --------------------------------------------------------- observers
    def subscribe(self, fn):
        self._subs.append(fn)

    def emit(self):
        for fn in list(self._subs):
            fn()

    # --------------------------------------------------------- flow lifecycle
    def reset_flow(self):
        self.steps = []
        self.flow = None
        self.active = None
        self.mode = "idle"
        self.title = ""
        self.sub = ""
        self.pct = None
        self.pct_label = ""
        self.stop_label = None
        self.emit()

    def start_flow(self, flow, steps, title="", sub=""):
        self.flow = flow
        self.steps = [dict(key=k, label=l, phase=p, status=CELL_TODO, purpose=u) for (k, l, p, u) in steps]
        self.active = None
        self.mode = "run"
        self.title = title
        self.sub = sub
        self.pct = None
        self.pct_label = ""
        self.stop_label = None
        self.emit()

    def index_of(self, key):
        for i, s in enumerate(self.steps):
            if s["key"] == key:
                return i
        return None

    def enter(self, key, mode="run"):
        """Mark the step with this key as the active one, earlier steps done."""
        i = self.index_of(key)
        if i is None:
            return
        for j in range(i):
            if self.steps[j]["status"] == CELL_TODO:
                self.steps[j]["status"] = CELL_DONE
        self.steps[i]["status"] = mode
        self.active = i
        self.pct = None
        self.pct_label = ""
        if self.mode != "err":
            self.mode = mode
        self.emit()

    def mark(self, key, status):
        i = self.index_of(key) if isinstance(key, str) else key
        if i is None:
            return
        self.steps[i]["status"] = status
        if self.active == i and status in (CELL_WAIT, CELL_RUN, CELL_ERR):
            self.mode = status
        self.emit()

    def enter_phase(self, phase):
        """Activate the first not-done step of a big phase (used by upstream tools)."""
        idx = None
        for i, s in enumerate(self.steps):
            if s["phase"] == phase and s["status"] != CELL_DONE:
                idx = i
                break
        if idx is None:
            return
        for j in range(idx):
            if self.steps[j]["status"] == CELL_TODO:
                self.steps[j]["status"] = CELL_DONE
        self.steps[idx]["status"] = CELL_RUN
        self.active = idx
        self.mode = "run"
        self.emit()

    def set_status(self, title=None, sub=None, pct=Ellipsis, pct_label=None,
                   mode=None, stop=Ellipsis):
        if title is not None:
            self.title = title
        if sub is not None:
            self.sub = sub
        if pct is not Ellipsis:
            self.pct = pct
        if pct_label is not None:
            self.pct_label = pct_label
        if mode is not None:
            self.mode = mode
        if stop is not Ellipsis:
            self.stop_label = stop
        if self.active is not None and mode in ("run", "wait", "err"):
            self.steps[self.active]["status"] = mode
        self.emit()

    def finish(self, ok, complete=False):
        if self.active is not None:
            self.steps[self.active]["status"] = CELL_DONE if ok else CELL_ERR
        if ok and complete:
            for s in self.steps:
                s["status"] = CELL_DONE
        self.mode = "done" if ok else "err"
        self.stop_label = None
        self.emit()

    # --------------------------------------------------------- derived views
    def running(self):
        return self.flow is not None and self.mode in ("run", "wait")

    def active_step(self):
        if self.active is not None and 0 <= self.active < len(self.steps):
            return self.steps[self.active]
        return None

    def phase_states(self):
        out = {}
        any_err = any(s["status"] == CELL_ERR for s in self.steps)
        for pi, ph in enumerate(PHASES):
            cells = [s["status"] for s in self.steps if s["phase"] == ph]
            if not cells:
                # a phase this flow skips is done once every earlier step is done and nothing failed
                earlier = [s["status"] for s in self.steps if PHASES.index(s["phase"]) < pi]
                out[ph] = "done" if (earlier and all(c == CELL_DONE for c in earlier) and not any_err) else "todo"
            elif any(c == CELL_ERR for c in cells):
                out[ph] = "err"
            elif any(c in (CELL_RUN, CELL_WAIT) for c in cells):
                out[ph] = "active"
            elif all(c == CELL_DONE for c in cells):
                out[ph] = "done"
            else:
                out[ph] = "todo"
        return out

    def counter(self):
        """Header counter: big-phase number / 5, the same five phases the left column shows."""
        if self.flow is None or self.active is None:
            return None
        step = self.steps[self.active]
        return PHASES.index(step["phase"]) + 1, len(PHASES)
