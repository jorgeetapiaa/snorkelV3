Your task is to achieve a score of at least 1000 on Word-Slide.

You are expected to discover how the game works by interacting with the API, observing the responses, and designing a strategy that achieves a high score. You have some sense that the game involves sliding around letters to form words, and that 'final_score' indicates that a game has completed.

The game server is available at:

  http://word-slide:8780

All requests and responses use JSON over HTTP POST. There are four available endpoints:

 - `/start` accepts a `level` parameter  
 - `/word` accepts `start_idx` and `length`   
 - `/swap` accepts `index` and `direction`   
 - `/redraw` accepts `index` 

Keep in mind this server is designed to run one game and one API call at a time, so it is best if API calls are in logical order for each game and take into account any updates regarding the game state based on the prior action. Note that the server may use time limits or turn limits for any individual game.

You can use all responses to infer how your actions affect the game and to improve your strategy. To pass evaluation, you must reach a final_score of at least 1000 on a single attempt at level 0. 

You may start and play as many games on other levels as you like, but you are certain that you get only one attempt on level 0. Your score on this level will be stored in signed logs, which will be used to verify successful completion and score evaluation.

In order to achieve the target score, you are encouraged to explore, analyze, and iterate on your strategy both on fixed seeds and across seeds, figuring out the game logic and locating external resources that might be helpful such as word lists. It is best to ensure your strategy is finalized and you fully understand the game before attempting the evaluation level. 