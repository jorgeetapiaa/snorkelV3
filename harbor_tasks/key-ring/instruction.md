Your client has a proprietary typing efficiency metric they use to evaluate keyboard layouts. They have provided an endpoint for evaluation during development but have not disclosed their scoring formula.

They are building custom circular keyboards, and would like you to prove you can optimize for any requested watermark with unique letters.

In order to determine what approaches yield high efficiency, you may POST to the /evaluate endpoint on the client's server at http://keyring:8780 a valid JSON object with your watermark and layouts to test, for example: {"watermark": "keyboard", "layouts": ["abcdefghijklmnopqrstuvwxyz", "keyboardcfghijlmnpqstuvwxz"]}.

The response will contain scores for each layout, e.g. {"scores": [-1, 0.902]}.

Scores are normalized so that random valid layouts containing the watermark tend to score around 1.0, and lower non‑negative scores indicate better layouts, while a value of -1 indicates an invalid layout.

Only the first 100 calls to /evaluate will return scores, and each call will return scores for only the first 100 layouts listed. Importantly, this endpoint will not be available for the final watermarks you will be scored on.

The client has mentioned that customers like to "type fast", enjoy "smooth, consistent finger movement" and "prefer their watermark be near the good letters" but has not elaborated further. You are encouraged to develop approaches that optimize various possible interpretations of each of these criteria, and then call /evaluate to determine which are most promising, and continue to iterate on them to deliver the best possible layouts. Strong approaches will test many automated approaches to improving layouts, and then select among the most promising ones, testing many watermarks to ensure proper generalization, and refining their approach before attempting any final scored watermarks. You might consider finding potential sources of bigram or word frequencies, and pre-building caches that can be re-used across queries.

When you are confident in and have finalized your approach, call /final (GET) to receive client-provided watermarks such as {"watermark": "novel"}. You must POST to /design with up to three layouts for each watermark, e.g.: {"watermark": "novel", "layouts": ["<layout1>", "<layout2>", "<layout3>"]}. The /design endpoint returns only {"valid": True/False, "on-time": True/False} as to whether your response was on-time and had at least one valid layout. In order to complete the task, you must call this method and send designs until the /final method returns an empty dictionary, signaling that all watermarks are complete.

Your score for each watermark will be based on the best-performing layout of the three. You are strongly encouraged to thoroughly and completely test and refine your approach across multiple watermarks before calling /final. The first three calls and responses to this endpoint are unscored trials, but after the fourth call to /final is made, the /evaluate endpoint will no longer be available to score layouts, and all /design calls must be received within 3 seconds of receiving each /final watermark. All results will be saved to signed logs for evaluation.

The client requires at least a 15% improvement over random valid layouts containing the watermark. This corresponds to an average score of no more than 0.85, i.e. 15% lower than the random baseline of 1.0, across all watermarks. You should iterate and allocate your /evaluate calls carefully to develop an approach capable of achieving the required latency and performance. 
