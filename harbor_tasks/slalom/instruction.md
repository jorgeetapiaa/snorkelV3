You are playing Slalom on your Ahari console. 

You are expected to learn by interacting with the game.

Commands on the server, http://slalom:8780, include:
- POST /steer: e.g. {"dir": "ul"} {"dir": "r"} {"dir": "c"}
- GET /final: starts the final scored run

What you must accomplish:
- Send at least one steering command
- Pass through at least one gate
- Complete a run by crossing the finish line
- Complete a practice run in under 3:00.
- Start the /final scored run 
- Complete the scored run in under 2:30.

Note that:
- Only one run exists at a time. Each request applies to the current run.
- All levels are distinct but have the same length from start to finish.
- The final run started via GET /final is the only one that counts, so improve your skill before triggering it.
- The server will record all milestones in signed logs, and the console will turn off once the final scored level is complete. 
- Understanding the screen, controls, and physics are key, before attempting the final scored level.
- In order to achieve the target times, it is best to avoid hazards, clear gates, and manage your trajectory.
- You might consider parsing all distinct characters that appear on screen, or examining all unexpected changes in state.
- You are welcome to explore the physics and controls without regard to time on your initial practice levels.
- As always, practice makes perfect, and it is best to only attempt the /final level when fully ready.