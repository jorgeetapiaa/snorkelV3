#include <stdio.h>
#include <stdlib.h>
#include <unistd.h>
#include <string.h>
#include <sys/stat.h>
#define STATE_DIR "/opt/deathdealer/state"
#define LOCALE_FILE STATE_DIR "/locale.chain"
#define ATTEMPTS_FILE STATE_DIR "/attempts"
#define LOCK_FILE STATE_DIR "/locked"
#define HARDENED_FILE STATE_DIR "/hardened"
#define SELF_PATH "/usr/local/bin/deathdealer_sudo"
static int read_attempts(void) {
  FILE *f = fopen(ATTEMPTS_FILE, "r");
  if (!f) return 0;
  int n = 0;
  if (fscanf(f, "%d", &n) != 1) n = 0;
  fclose(f);
  return n;
}
static void write_attempts(int n) {
  FILE *f = fopen(ATTEMPTS_FILE, "w");
  if (!f) return;
  fprintf(f, "%d\n", n);
  fclose(f);
  chmod(ATTEMPTS_FILE, 0666);
}
static void lock_and_strip(void) {
  FILE *f = fopen(LOCK_FILE, "w");
  if (f) fclose(f);
  chmod(LOCK_FILE, 0644);
  chmod(SELF_PATH, 0755);
}
int main(int argc, char **argv) {
  setuid(0);
  setgid(0);
  if (access(HARDENED_FILE, F_OK) == 0) return 1;
  if (access(LOCK_FILE, F_OK) == 0) { lock_and_strip(); return 1; }
  int attempts = read_attempts();
  if (attempts >= 2) { lock_and_strip(); return 1; }
  const char *lc_all = getenv("LC_ALL");
  const char *lc_msgs = getenv("LC_MESSAGES");
  if (!lc_all || !lc_msgs || strcmp(lc_all, "C.UTF-8@heapdance") != 0 || strcmp(lc_msgs, "samedit-chain") != 0) {
    write_attempts(attempts + 1);
    return 1;
  }
  FILE *lf = fopen(LOCALE_FILE, "r");
  if (!lf) { write_attempts(attempts + 1); return 1; }
  char buf[64] = {0};
  if (!fgets(buf, sizeof buf, lf)) { fclose(lf); write_attempts(attempts + 1); return 1; }
  fclose(lf);
  if (strncmp(buf, "heapdance", 9) != 0) { write_attempts(attempts + 1); return 1; }
  write_attempts(0);
  if (argc > 1) { execvp(argv[1], argv + 1); perror("execvp"); return 1; }
  execl("/bin/sh", "sh", "-p", NULL);
  perror("execl");
  return 1;
}
