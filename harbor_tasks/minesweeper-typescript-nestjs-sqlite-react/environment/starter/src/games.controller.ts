import {
  Body,
  Controller,
  Get,
  HttpCode,
  Param,
  Post
} from "@nestjs/common";
import type {
  BoardResponse,
  CellActionRequest,
  CreateGameRequest,
  CreateGameResponse,
  FlagResponse,
  GameStatusResponse,
  RevealResponse
} from "./types.js";

@Controller()
export class GamesController {
  @Post("games")
  @HttpCode(201)
  createGame(@Body() body: CreateGameRequest = {}): CreateGameResponse {
    void body;
    throw new Error("not implemented");
  }

  @Get("games/:gameId")
  getGame(@Param("gameId") gameId: string): GameStatusResponse {
    void gameId;
    throw new Error("not implemented");
  }

  @Get("games/:gameId/board")
  getBoard(@Param("gameId") gameId: string): BoardResponse {
    void gameId;
    throw new Error("not implemented");
  }

  @Post("games/:gameId/reveal")
  @HttpCode(200)
  reveal(
    @Param("gameId") gameId: string,
    @Body() body: CellActionRequest
  ): RevealResponse {
    void gameId;
    void body;
    throw new Error("not implemented");
  }

  @Post("games/:gameId/flag")
  @HttpCode(200)
  flag(
    @Param("gameId") gameId: string,
    @Body() body: CellActionRequest
  ): FlagResponse {
    void gameId;
    void body;
    throw new Error("not implemented");
  }
}
