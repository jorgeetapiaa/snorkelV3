/*
 * buddy.h — buddy allocator backend
 */

#ifndef BUDDY_H
#define BUDDY_H

#include <stddef.h>
#include <stdint.h>

typedef struct buddy_heap buddy_heap_t;

buddy_heap_t *buddy_create(size_t heap_size);
void          buddy_destroy(buddy_heap_t *heap);

void *buddy_alloc(buddy_heap_t *heap, size_t size);
void  buddy_free(buddy_heap_t *heap, void *ptr, size_t size);

/* Returns number of free bytes currently tracked */
size_t buddy_free_bytes(buddy_heap_t *heap);

#endif /* BUDDY_H */
