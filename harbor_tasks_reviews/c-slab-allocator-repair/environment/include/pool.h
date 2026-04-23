/*
 * pool.h — fixed-size object pool (thin wrapper over slab cache)
 */

#ifndef POOL_H
#define POOL_H

#include <stddef.h>

typedef struct object_pool object_pool_t;

object_pool_t *pool_create(const char *name, size_t obj_size, size_t capacity);
void           pool_destroy(object_pool_t *p);

void          *pool_get(object_pool_t *p);
void           pool_put(object_pool_t *p, void *obj);

size_t         pool_available(const object_pool_t *p);
size_t         pool_capacity(const object_pool_t *p);

#endif /* POOL_H */
