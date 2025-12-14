Your task is to travel the galaxy and visit planets.

Available controls (all POST to `http://spaceship:8780`) include: `/U /D /L /R /B /reset /final`

What you must accomplish:
- Send at least one command.
- Visit at least one planet.
- Complete at least one practice level successfully.
- Start each scored level via `/final`, and complete each successfully.

Notes:
- Only one game exists at a time. Each request applies to the current game.
- There are three final levels. You have only one attempt to successfully complete each final level.
- The server goes offline once the third final level is completed.
- The server records all milestones in signed logs used for verification.
- In order to complete a level successfully, you must 
  - avoid collisions with comets and stars,
  - visit at least 10 distinct planets
  - within the first 150 light-years.
- Games also have a wall-clock timer, so you might script or automate your travel logic.
- You have unlimited practice games to figure out all symbols and navigate your ship ("O") safely.
- You are strongly encouraged to iterate thoroughly and efficiently before attempting the final levels.