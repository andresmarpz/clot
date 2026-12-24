# Showcase

Large builds that show what Clot draws, and how fast. Each scene is a script: `voxel.py` is the kit that they are
sculpted with, `live.py` plays them through the server for agents and measures. No file here holds anything of Mojang's;
the pictures need your own game, as always.

    python -m venv /tmp/showcase && /tmp/showcase/bin/pip install numpy
    cd bench/showcase
    /tmp/showcase/bin/python live.py steps castle /tmp/castle

`CLOT` names the program if it isn't in the folder of the project. A time counts from sending an edit until the whole
picture is back, as an agent sees it. Of several runs the one in the middle is shown, not the best.
