#include "kernel/types.h"
#include "kernel/stat.h"
#include "user/user.h"

#define N 5

struct procstats {
  uint64 arrival;
  uint64 first_run;
  uint64 duration;
  uint64 completion;
  uint64 runnable_time;
  int context_switches;
};

// Run N jobs, print their stats, and return average turnaround.
int
run_jobs(int *work, struct procstats *st)
{
  int pids[N];
  int total = 0;

  for (int i = 0; i < N; i++) {
    pids[i] = fork();
    if (pids[i] < 0) {
      printf("fork failed\n");
      exit(1);
    }
    if (pids[i] == 0) {
      for (volatile int j = 0; j < work[i]; j++) {
      }
      exit(0);
    }
  }

  for (int i = 0; i < N; i++)
    while (childstats(pids[i], &st[i]) < 0)
      pause(1);
  for (int i = 0; i < N; i++)
    wait(0);

  for (int i = 0; i < N; i++) {
    int turnaround = st[i].completion - st[i].arrival;
    printf("job %d: work=%d response=%ld turnaround=%d waiting=%ld runs=%d, runnable=%ld\n",
           i + 1, work[i], st[i].first_run - st[i].arrival, turnaround,
           turnaround - st[i].duration, st[i].context_switches, st[i].runnable_time);
    total += turnaround / N;
  }
  printf("average turnaround=%d\n", total);
  return total;
}
int
is_fifo(struct procstats *st)
{
  for (int i = 0; i < N; i++) {
    if (st[i].context_switches != 1)
      return 0;
    if (i > 0 && st[i].first_run < st[i - 1].completion)
      return 0;
  }
  return 1;
}

int
main(void)
{
  int equal[N] = {100000000, 100000000, 100000000, 100000000, 100000000};
  int long_first[N] = {300000000, 3000000, 3000000, 3000000, 3000000};
  int long_last[N] = {3000000, 3000000, 3000000, 3000000, 300000000};
  struct procstats st[N];

  if (setsched(SCHED_FIFO) < 0) {
    printf("setsched failed\n");
    exit(1);
  }

  printf("Test 1: equal jobs\n");
  run_jobs(equal, st);
  printf("arrival order, no preemption: %s\n\n", is_fifo(st) ? "PASS" : "FAIL");

  printf("Test 2: long job first\n");
  int avg_first = run_jobs(long_first, st);
  printf("short jobs wait for long job: %s\n\n", is_fifo(st) ? "PASS" : "FAIL");

  printf("Test 3: long job last\n");
  int avg_last = run_jobs(long_last, st);
  printf("arrival order, no preemption: %s\n", is_fifo(st) ? "PASS" : "FAIL");
  printf("convoy effect (long first is slower): %s\n",
         avg_first > avg_last ? "PASS" : "FAIL");
  exit(0);
}
