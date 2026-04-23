export function actionSchema() {
  return {
    endpoint: "POST /act",
    body: {
      actions: {
        w1: "WALK U SAMPLE L TAP R",
      },
    },
    verbs: ["WAIT", "WALK <U|D|L|R>", "SAMPLE <U|D|L|R>", "TAP <U|D|L|R>", "COLLECT <U|D|L|R>"],
    max_primitives_per_worker: 3,
  };
}
