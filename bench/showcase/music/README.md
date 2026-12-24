# The soundtrack

51 seconds of drum & bass at 174 beats a minute, made by a program: every drum, bass and hit is computed, no samples.
`song.blood` is the arrangement, `synth.blood` the instruments, `main.blood` the mix. `ticks.txt` has the moments of the
castle's 75 edits, in seconds from bar 8: first as they were, then at half their speed.

It needs `pkg/audio` of [Blood](https://github.com/anomalyco/blood), which isn't here. Beside each other in a folder `pkg`:
that package and this folder, and above them a `workspace.blood` like this:

    Workspace {
        members: ["pkg/*"]
        toolchain: "0.0.22"
    }

Then `blood build music.main --release -o music` and `music ticks.txt out/film.wav`, where `out` has to exist. It also
writes the parts one by one, and `hits.json` with the moment of every hit.
