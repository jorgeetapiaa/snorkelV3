// A rejected move. The CLI surfaces the message to the player and refuses to
// record the move in the journal; the engine raises these for any illegal or
// out-of-phase action.
export class MoveError extends Error {
  constructor(kind, message) {
    super(message);
    this.name = "MoveError";
    this.kind = kind;
  }
}

// A malformed move (bad shape, index out of range, missing target).
export function badRequest(message) {
  return new MoveError("invalid", message);
}

// A move that is well formed but illegal in the current game state.
export function conflict(message = "illegal move") {
  return new MoveError("illegal", message);
}
