"""GPU & system telemetry sampler using NVML (pynvml) for RTX 5060 Ti benchmarking."""

from __future__ import annotations

import threading
import time
from dataclasses import dataclass, field
from typing import Optional

try:
    import pynvml
    _HAS_NVML = True
except Exception:
    _HAS_NVML = False


@dataclass
class GpuSnapshot:
    gpu_name: str = "unknown"
    vram_used_mib: float = 0.0
    vram_total_mib: float = 0.0
    gpu_util_pct: float = 0.0
    power_w: float = 0.0
    temp_c: float = 0.0


class GpuMonitor:
    """Background NVML sampler measuring peak VRAM, mean power (W), and energy (Wh) across a job."""

    def __init__(self, device_index: int = 0, interval_s: float = 0.25):
        self.device_index = device_index
        self.interval_s = interval_s
        self._stop = threading.Event()
        self._thread: Optional[threading.Thread] = None
        self.samples: list[GpuSnapshot] = []
        self._t0: float = 0.0
        self._t1: float = 0.0
        self._handle = None
        self.gpu_name = "unavailable"

    def __enter__(self) -> "GpuMonitor":
        self._t0 = time.perf_counter()
        if _HAS_NVML:
            try:
                pynvml.nvmlInit()
                self._handle = pynvml.nvmlDeviceGetHandleByIndex(self.device_index)
                name = pynvml.nvmlDeviceGetName(self._handle)
                self.gpu_name = name.decode() if isinstance(name, bytes) else str(name)
                self._sample_once()
                self._thread = threading.Thread(target=self._run, daemon=True)
                self._thread.start()
            except Exception:
                self._handle = None
        return self

    def _sample_once(self) -> None:
        if self._handle is None:
            return
        try:
            mem = pynvml.nvmlDeviceGetMemoryInfo(self._handle)
            util = pynvml.nvmlDeviceGetUtilizationRates(self._handle)
            power_mw = pynvml.nvmlDeviceGetPowerUsage(self._handle)
            temp = pynvml.nvmlDeviceGetTemperature(self._handle, pynvml.NVML_TEMPERATURE_GPU)
            self.samples.append(
                GpuSnapshot(
                    gpu_name=self.gpu_name,
                    vram_used_mib=mem.used / (1024 * 1024),
                    vram_total_mib=mem.total / (1024 * 1024),
                    gpu_util_pct=float(util.gpu),
                    power_w=power_mw / 1000.0,
                    temp_c=float(temp),
                )
            )
        except Exception:
            pass

    def _run(self) -> None:
        while not self._stop.wait(self.interval_s):
            self._sample_once()

    def __exit__(self, exc_type, exc, tb) -> None:
        self._stop.set()
        if self._thread is not None:
            self._thread.join(timeout=2.0)
        self._sample_once()
        self._t1 = time.perf_counter()
        if _HAS_NVML and self._handle is not None:
            try:
                pynvml.nvmlShutdown()
            except Exception:
                pass

    def summary(self) -> dict:
        elapsed_s = max(self._t1 - self._t0, 1e-6)
        if not self.samples:
            return {
                "gpu_name": self.gpu_name,
                "elapsed_s": round(elapsed_s, 3),
                "n_samples": 0,
            }
        mean_power_w = sum(s.power_w for s in self.samples) / len(self.samples)
        energy_wh = mean_power_w * (elapsed_s / 3600.0)
        return {
            "gpu_name": self.gpu_name,
            "elapsed_s": round(elapsed_s, 3),
            "n_samples": len(self.samples),
            "peak_vram_mib": round(max(s.vram_used_mib for s in self.samples), 1),
            "vram_total_mib": round(self.samples[0].vram_total_mib, 1),
            "mean_gpu_util_pct": round(sum(s.gpu_util_pct for s in self.samples) / len(self.samples), 1),
            "peak_gpu_util_pct": round(max(s.gpu_util_pct for s in self.samples), 1),
            "mean_power_w": round(mean_power_w, 2),
            "peak_power_w": round(max(s.power_w for s in self.samples), 2),
            "energy_wh": round(energy_wh, 5),
            "peak_temp_c": round(max(s.temp_c for s in self.samples), 1),
        }
