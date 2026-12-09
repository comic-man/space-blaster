# Space Blaster

An arcade shooter with a browser edition and a Python desktop edition.

## Browser edition

[Play Space Blaster](https://comic-man.github.io/space-blaster/), or serve the repository locally with `python -m http.server 8000` and visit http://localhost:8000.

- **W / A / S / D** moves the ship within the lower flight lane.
- **Space** fires.
- Select **Start Game** to begin and **Play Again?** after a run.

The browser edition saves the top eight nonzero scores in local storage for this browser and site.

## Python desktop edition

Use Python 3 with Tkinter and run `python space_blaster.py`. On Windows you can also run `launch_space_blaster.bat`.

The desktop edition uses the same movement and firing controls. If your score qualifies, enter your pilot name and press **Enter** to save it to the desktop leaderboard in `leaderboard.json` next to the script.

## License

[MIT](LICENSE)
