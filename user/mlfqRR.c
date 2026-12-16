#include "kernel/fcntl.h"
#include "kernel/types.h"
#include "kernel/stat.h"
#include "user/user.h"

#define NUM_PROCS   3
#define WORK_TICKS  20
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
mlfqRR(void)
{
  printf("mlfqRR: running...\n");
  int chunks_per_tick = calibrate_chunks_per_tick();
  int pids[NUM_PROCS];
  struct procstats stats[NUM_PROCS];

  // Align near a tick boundary so all forks complete within one slice.
  pause(1);

  for (int i = 0; i < NUM_PROCS; i++) {
    pids[i] = fork();
    if (pids[i] < 0) {
      printf("mlfqRR: fork failed\n");
      for (int j = 0; j < i; j++)
        kill(pids[j]);
      for (int j = 0; j < i; j++)
        wait(0);
      exit(1);
    }
    if (pids[i] == 0) {
      burn_cpu_ticks(WORK_TICKS, chunks_per_tick);
      exit(0);
    }
  }

  for (int i = 0; i < NUM_PROCS; i++) {
    if (collect_childstats(pids[i], &stats[i]) < 0) {
      printf("mlfqRR: childstats failed for child %d\n", i);
      for (int j = 0; j < NUM_PROCS; j++)
        wait(0);
      exit(1);
    }
  }

  for (int i = 0; i < NUM_PROCS; i++)
    wait(0);

  int fd = open_logfile();
  if (fd < 0) {
    printf("mlfqRR: open logfile.txt failed\n");
    exit(1);
  }
  for (int i = 0; i < NUM_PROCS; i++) {
    char label[12];
    label[0] = 'r';
    label[1] = 'r';
    label[2] = '_';
    label[3] = '0' + i;
    label[4] = 0;
    log_childstats(fd, "mlfqRR", label, pids[i], &stats[i]);
  }
  close(fd);

  printf("mlfqRR: done (wrote logfile.txt)\n");
}

int
main(void)
{
  if (setsched(SCHED_MLFQ) < 0) {
    printf("mlfqRR: setsched failed\n");
    exit(1);
  }
  mlfqRR();
  exit(0);
}
