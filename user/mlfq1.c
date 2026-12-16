#include "kernel/fcntl.h"
#include "kernel/types.h"
#include "kernel/stat.h"
#include "user/user.h"

#define LONG_TICKS  26
#define SHORT_TICKS 2
#define CALIB_CHUNK 100000
#define CALIB_TICKS 4

struct procstats {
  uint64 arrival;
  uint64 first_run;
  uint64 duration;
  uint64 completion;
  uint64 runnable_time;
  int context_switches;
};

static void
burn_iters(int iters)
{
  volatile int i;
  for (i = 0; i < iters; i++) {
  }
}

static int
calibrate_chunks_per_tick(void)
{
  int pfd[2];
  if (pipe(pfd) < 0)
    return 100;

  int pid = fork();
  if (pid < 0) {
    close(pfd[0]);
    close(pfd[1]);
    return 100;
  }

  if (pid == 0) {
    close(pfd[0]);
    int t0 = uptime();
    while (uptime() == t0) {
    }
    int start = uptime();
    int chunks = 0;
    while (uptime() - start < CALIB_TICKS) {
      burn_iters(CALIB_CHUNK);
      chunks++;
    }
    int per_tick = chunks / CALIB_TICKS;
    if (per_tick < 1)
      per_tick = 1;
    write(pfd[1], &per_tick, sizeof(per_tick));
    close(pfd[1]);
    exit(0);
  }

  close(pfd[1]);
  int per_tick = 100;
  if (read(pfd[0], &per_tick, sizeof(per_tick)) != sizeof(per_tick))
    per_tick = 100;
  close(pfd[0]);
  wait(0);
  if (per_tick < 1)
    per_tick = 1;
  return per_tick;
}

static void
burn_cpu_ticks(int cpu_ticks, int chunks_per_tick)
{
  for (int t = 0; t < cpu_ticks; t++) {
    for (int c = 0; c < chunks_per_tick; c++) {
      burn_iters(CALIB_CHUNK);
    }
  }
}

static int
collect_childstats(int pid, struct procstats *st)
{
  for (int tries = 0; tries < 5000; tries++) {
    if (childstats(pid, st) == 0)
      return 0;
    pause(1);
  }
  return -1;
}

static int
open_logfile(void)
{
  int fd = open("logfile.txt", O_CREATE | O_RDWR);
  if (fd < 0)
    return -1;

  struct stat st;
  if (fstat(fd, &st) == 0 && st.size > 32768) {
    close(fd);
    return open("logfile.txt", O_CREATE | O_WRONLY | O_TRUNC);
  }

  char buf[256];
  while (read(fd, buf, sizeof(buf)) > 0) {
  }
  return fd;
}

static void
log_childstats(int fd, const char *test_name, const char *label, int pid,
               struct procstats *st)
{
  fprintf(
    fd,
    "test=%s label=%s pid=%d arrival=%ld first_run=%ld duration=%ld "
    "completion=%ld context_switches=%d\n",
    test_name, label, pid, st->arrival, st->first_run, st->duration,
    st->completion, st->context_switches);
}

void
mlfq1(void)
{
  printf("mlfq1: running...\n");
  int chunks_per_tick = calibrate_chunks_per_tick();
  struct procstats long_st, short_st;

  int long_pid = fork();
  if (long_pid < 0) {
    printf("mlfq1: fork failed\n");
    exit(1);
  }
  if (long_pid == 0) {
    burn_cpu_ticks(LONG_TICKS, chunks_per_tick);
    exit(0);
  }

  // Let long_job run long enough (> 12 ticks) to demote to lowest queue.
  pause(14);

  int short_pid = fork();
  if (short_pid < 0) {
    printf("mlfq1: short fork failed\n");
    kill(long_pid);
    wait(0);
    exit(1);
  }
  if (short_pid == 0) {
    burn_cpu_ticks(SHORT_TICKS, chunks_per_tick);
    exit(0);
  }

  if (collect_childstats(short_pid, &short_st) < 0 ||
      collect_childstats(long_pid, &long_st) < 0) {
    printf("mlfq1: childstats failed\n");
    wait(0);
    wait(0);
    exit(1);
  }

  wait(0);
  wait(0);

  int fd = open_logfile();
  if (fd < 0) {
    printf("mlfq1: open logfile.txt failed\n");
    exit(1);
  }
  log_childstats(fd, "mlfq1", "long_job", long_pid, &long_st);
  log_childstats(fd, "mlfq1", "short_job", short_pid, &short_st);
  close(fd);

  printf("mlfq1: done (wrote logfile.txt)\n");
}

int
main(void)
{
  if (setsched(SCHED_MLFQ) < 0) {
    printf("mlfq1: setsched failed\n");
    exit(1);
  }
  mlfq1();
  exit(0);
}
