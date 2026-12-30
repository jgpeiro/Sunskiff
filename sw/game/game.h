/*
 * game.h - top level of the game: call game_init once, then game_frame forever.
 */
#ifndef GAME_H
#define GAME_H
void game_init(void);
void game_frame(void);                              /* one picture = 1/30 s      */
#endif
