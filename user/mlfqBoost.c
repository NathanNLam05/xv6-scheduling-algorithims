#include "kernel/fcntl.h"
#include "kernel/types.h"
#include "kernel/stat.h"
#include "user/user.h"

#define HOG_TICKS     20
#define NUM_BLOCKERS  11
#define BLOCKER_TICKS 9
#define CALIB_CHUNK   100000
#define CALIB_TICKS   4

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
mlfqBoost(void)
{
  printf("mlfqBoost: running...\n");
  int chunks_per_tick = calibrate_chunks_per_tick();
  int blocker_pids[NUM_BLOCKERS];
  struct procstats hog_st;
  struct procstats blocker_st[NUM_BLOCKERS];

  int hog_pid = fork();
  if (hog_pid < 0) {
    printf("mlfqBoost: hog fork failed\n");
    exit(1);
  }
  if (hog_pid == 0) {
    burn_cpu_ticks(HOG_TICKS, chunks_per_tick);
    exit(0);
  }

  // Run hog > 12 ticks so it drops to queue 3 with remaining work left.
  pause(15);

  int done_pipe[2];
  if (pipe(done_pipe) < 0) {
    printf("mlfqBoost: pipe failed\n");
    kill(hog_pid);
    wait(0);
    exit(1);
  }

  // Keep queues 0..2 busy for > PRIORITY_BOOST_INTERVAL (67) ticks without
  // letting any blocker drop into queue 3. Pipe handoff wakes parent at
  // priority 0 so hog (priority 3) cannot run until priority boost triggers.
  for (int k = 0; k < NUM_BLOCKERS; k++) {
    blocker_pids[k] = fork();
    if (blocker_pids[k] < 0) {
      printf("mlfqBoost: blocker fork failed\n");
      close(done_pipe[0]);
      close(done_pipe[1]);
      kill(hog_pid);
      for (int j = 0; j < k; j++)
        wait(0);
      wait(0);
      exit(1);
    }
    if (blocker_pids[k] == 0) {
      close(done_pipe[0]);
      burn_cpu_ticks(BLOCKER_TICKS, chunks_per_tick);
      char done = 1;
      write(done_pipe[1], &done, 1);
      close(done_pipe[1]);
      exit(0);
    }

    char done = 0;
    if (read(done_pipe[0], &done, 1) != 1) {
      printf("mlfqBoost: pipe read failed on blocker %d\n", k);
      close(done_pipe[0]);
      close(done_pipe[1]);
      kill(hog_pid);
      for (int j = 0; j <= k; j++)
        wait(0);
      wait(0);
      exit(1);
    }
  }

  close(done_pipe[0]);
  close(done_pipe[1]);

  if (collect_childstats(hog_pid, &hog_st) < 0) {
    printf("mlfqBoost: childstats failed for hog\n");
    for (int k = 0; k < NUM_BLOCKERS + 1; k++)
      wait(0);
    exit(1);
  }

  for (int k = 0; k < NUM_BLOCKERS; k++) {
    if (collect_childstats(blocker_pids[k], &blocker_st[k]) < 0) {
      printf("mlfqBoost: childstats failed for blocker %d\n", k);
      for (int j = 0; j < NUM_BLOCKERS + 1; j++)
        wait(0);
      exit(1);
    }
  }

  for (int k = 0; k < NUM_BLOCKERS + 1; k++)
    wait(0);

  int fd = open_logfile();
  if (fd < 0) {
    printf("mlfqBoost: open logfile.txt failed\n");
    exit(1);
  }
  log_childstats(fd, "mlfqBoost", "starved_hog", hog_pid, &hog_st);
  for (int k = 0; k < NUM_BLOCKERS; k++) {
    char label[16];
    label[0] = 'b';
    label[1] = 'l';
    label[2] = 'o';
    label[3] = 'c';
    label[4] = 'k';
    label[5] = 'e';
    label[6] = 'r';
    label[7] = '_';
    if (k < 10) {
      label[8] = '0' + k;
      label[9] = 0;
    } else {
      label[8] = '0' + (k / 10);
      label[9] = '0' + (k % 10);
      label[10] = 0;
    }
    log_childstats(fd, "mlfqBoost", label, blocker_pids[k], &blocker_st[k]);
  }
  close(fd);

  printf("mlfqBoost: done (wrote logfile.txt)\n");
}

int
main(void)
{
  if (setsched(SCHED_MLFQ) < 0) {
    printf("mlfqBoost: setsched failed\n");
    exit(1);
  }
  mlfqBoost();
  exit(0);
}
