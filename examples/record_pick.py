"""Record a contact-driven pick and place with a Cartesian gripper."""

import argparse
from pathlib import Path

import mujoco as mj
import numpy as np


def record(path):
    m = mj.MjModel.from_xml_path(str(Path(__file__).with_name("pick.xml")))
    d = mj.MjData(m)
    part = m.geom("part").id
    pads = [m.geom(name).id for name in ("pad_l", "pad_r")]
    times, poses, touching = [], [], []

    def ramp(start, end):
        u = np.clip((d.time - start) / (end - start), 0, 1)
        return u * u * (3 - 2 * u)

    for _ in range(round(4 / m.opt.timestep) + 1):
        mj.mj_forward(m, d)
        contacts = {
            int(a if b == part else b)
            for (a, b), dist in zip(d.contact.geom, d.contact.dist)
            if dist <= 0 and part in (a, b)
        }
        times.append(d.time)
        poses.append(d.qpos.copy())
        touching.append([pad in contacts for pad in pads])
        jaw = 0.034 * (ramp(0.75, 1.0) - ramp(2.85, 3.1))
        lift = -0.094 * (
            ramp(0.15, 0.7) - ramp(1.12, 1.6) + ramp(2.35, 2.82) - ramp(3.15, 3.7)
        )
        d.ctrl[:] = [0.22 * ramp(1.65, 2.3), lift, jaw, jaw]
        mj.mj_step(m, d)

    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("xb") as out:
        np.savez(out, time=times, qpos=poses, touching=touching)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("output", type=Path)
    record(parser.parse_args().output)
