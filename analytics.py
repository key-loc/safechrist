from __future__ import annotations

import numpy as np
import pandas as pd

from data import LOCATIONS, BASE_LAT, BASE_LON


def kmeans(points: np.ndarray, k: int, iters: int = 100, seed: int = 0):
    rng = np.random.default_rng(seed)
    centres = points[rng.choice(len(points), k, replace=False)]
    for _ in range(iters):
        dist = np.linalg.norm(points[:, None, :] - centres[None, :, :], axis=2)
        labels = dist.argmin(axis=1)
        new = np.array([points[labels == i].mean(axis=0) if (labels == i).any() else centres[i]
                        for i in range(k)])
        if np.allclose(new, centres):
            break
        centres = new
    return labels, centres


def _nearest_location(lat: float, lon: float) -> str:
    return min(LOCATIONS, key=lambda n: (BASE_LAT + LOCATIONS[n][0] - lat) ** 2
                                        + (BASE_LON + LOCATIONS[n][1] - lon) ** 2)


def hotspot_zones(df: pd.DataFrame, k: int) -> pd.DataFrame:
    if len(df) < max(k, 2):
        return pd.DataFrame(columns=["zone", "lat", "lon", "incidents", "risk_score", "near"])
    pts = df[["lat", "lon"]].to_numpy()
    labels, centres = kmeans(pts, k)
    out = []
    for i, (lat, lon) in enumerate(centres):
        m = labels == i
        out.append({"cluster": i, "lat": lat, "lon": lon, "incidents": int(m.sum()),
                    "risk_score": int(df.loc[m, "sev_score"].sum()),
                    "near": _nearest_location(lat, lon)})
    z = pd.DataFrame(out).sort_values("risk_score", ascending=False).reset_index(drop=True)
    z["zone"] = [f"Zone {i + 1}" for i in range(len(z))]
    z["risk_level"] = np.where(z.index == 0, "High risk", np.where(z.index < max(2, k // 2), "Medium", "Low"))
    return z


def flag_peaks(counts: pd.Series, z: float = 1.0) -> tuple[pd.Series, float]:
    thr = float(counts.mean() + z * counts.std(ddof=0))
    return counts > thr, thr
