#include <stdint.h>

uint32_t tb_crc32_fold(const unsigned char *buf, unsigned len) {
  uint32_t acc = 0;
  unsigned i;
  for (i = 0; i < len; i++) {
    acc = (acc + buf[i]) * 2654435761u;
  }
  return acc;
}
