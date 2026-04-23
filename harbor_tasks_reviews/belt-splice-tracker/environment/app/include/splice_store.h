#ifndef SPLICE_STORE_H
#define SPLICE_STORE_H

#include <stddef.h>
#include <stdint.h>

typedef struct SledDB SledDB;

/* Open a Sled database at the given path. Returns NULL on failure. */
SledDB *sled_open(const char *path);

/* Close and free a Sled database handle. */
void sled_close(SledDB *db);

/* Insert a key-value pair. Returns 0 on success, -1 on error. */
int sled_insert(SledDB *db, const uint8_t *key, size_t key_len,
                const uint8_t *value, size_t value_len);

/*
 * Retrieve a value by key.
 * Returns 0 on success (value_out and value_len_out are set),
 *         1 if the key was not found,
 *        -1 on error.
 * Caller must free *value_out with sled_free_value().
 */
int sled_get(SledDB *db, const uint8_t *key, size_t key_len,
             uint8_t **value_out, size_t *value_len_out);

/* Free a value buffer returned by sled_get. */
void sled_free_value(uint8_t *value, size_t value_len);

/* Delete a key. Returns 0 on success, -1 on error. */
int sled_delete(SledDB *db, const uint8_t *key, size_t key_len);

/* Callback type for sled_scan_prefix. */
typedef void (*SledScanCallback)(const uint8_t *key, size_t key_len,
                                 const uint8_t *value, size_t value_len,
                                 void *ctx);

/* Iterate over all keys matching the given prefix, invoking callback for each.
 * Returns 0 on success, -1 on error. */
int sled_scan_prefix(SledDB *db, const uint8_t *prefix, size_t prefix_len,
                     SledScanCallback callback, void *ctx);

/* Flush all pending writes to disk. Returns 0 on success, -1 on error. */
int sled_flush(SledDB *db);

#endif
