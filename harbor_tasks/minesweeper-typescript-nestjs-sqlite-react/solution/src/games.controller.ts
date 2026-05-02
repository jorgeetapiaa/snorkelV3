import {
  Body,
  Controller,
  Get,
  HttpCode,
  HttpException,
  HttpStatus,
  Param,
  Post
} from "@nestjs/common";
import { createGameRecord, updateGameState } from "./db.js";
import { createGame, getGame, getVisibleBoard, revealCell, toggleFlag } from "./engine.js";

@Controller()
export class GamesController {
  @Post("games")
  @HttpCode(201)
  createGame(@Body() body: { seed?: unknown } = {}): { gameId: string } {
    const seedRaw = body?.seed;
    let seed: number | undefined;
    if (seedRaw !== undefined && seedRaw !== null) {
      if (typeof seedRaw !== "number" || !Number.isInteger(seedRaw) || seedRaw < 0) {
        throw new HttpException(
          { error: "seed must be a nonnegative integer" },
          HttpStatus.BAD_REQUEST
        );
      }
      seed = seedRaw;
    }
    const game = createGame(seed);
    createGameRecord(game.id);
    return { gameId: game.id };
  }

  @Get("games/:gameId")
  getGame(
    @Param("gameId") gameId: string
  ): { gameId: string; state: string; gameOver: boolean; won: boolean; lost: boolean } {
    const game = getGame(gameId);
    if (!game) {
      throw new HttpException({ error: "game not found" }, HttpStatus.NOT_FOUND);
    }
    const state = game.won ? "won" : game.lost ? "lost" : "active";
    return {
      gameId: game.id,
      state,
      gameOver: game.gameOver,
      won: game.won,
      lost: game.lost
    };
  }

  @Get("games/:gameId/board")
  getBoard(@Param("gameId") gameId: string): { board: number[][] } {
    const game = getGame(gameId);
    if (!game) {
      throw new HttpException({ error: "game not found" }, HttpStatus.NOT_FOUND);
    }
    return { board: getVisibleBoard(game) };
  }

  @Post("games/:gameId/reveal")
  @HttpCode(200)
  reveal(
    @Param("gameId") gameId: string,
    @Body() body: { row?: unknown; col?: unknown }
  ): { board: number[][]; gameOver: boolean; won: boolean; lost: boolean } {
    const game = getGame(gameId);
    if (!game) {
      throw new HttpException({ error: "game not found" }, HttpStatus.NOT_FOUND);
    }

    const row = body?.row;
    const col = body?.col;
    if (
      typeof row !== "number" ||
      typeof col !== "number" ||
      !Number.isInteger(row) ||
      !Number.isInteger(col)
    ) {
      throw new HttpException({ error: "invalid input" }, HttpStatus.BAD_REQUEST);
    }

    try {
      revealCell(game, row, col);
    } catch (error) {
      throw new HttpException({ error: (error as Error).message }, HttpStatus.BAD_REQUEST);
    }

    if (game.gameOver) {
      updateGameState(game.id, game.won ? "won" : "lost");
    }

    return {
      board: getVisibleBoard(game),
      gameOver: game.gameOver,
      won: game.won,
      lost: game.lost
    };
  }

  @Post("games/:gameId/flag")
  @HttpCode(200)
  flag(
    @Param("gameId") gameId: string,
    @Body() body: { row?: unknown; col?: unknown }
  ): { board: number[][] } {
    const game = getGame(gameId);
    if (!game) {
      throw new HttpException({ error: "game not found" }, HttpStatus.NOT_FOUND);
    }
    const row = body?.row;
    const col = body?.col;
    if (
      typeof row !== "number" ||
      typeof col !== "number" ||
      !Number.isInteger(row) ||
      !Number.isInteger(col)
    ) {
      throw new HttpException({ error: "invalid input" }, HttpStatus.BAD_REQUEST);
    }
    try {
      toggleFlag(game, row, col);
    } catch (error) {
      throw new HttpException({ error: (error as Error).message }, HttpStatus.BAD_REQUEST);
    }
    return { board: getVisibleBoard(game) };
  }
}
