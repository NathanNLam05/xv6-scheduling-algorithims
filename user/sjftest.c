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

int
main(void)
{
  int work[N] = {200000000, 20000000, 100000000, 5000000, 20000000};
  int pids[N];
  struct procstats st[N];
  int order_ok = 1, once_ok = 1;

  if (setsched(SCHED_SJF) < 0) {
    printf("setsched failed\n");
    exit(1);
  }

  for (int i = 0; i < N; i++) {
    setjoblen(work[i]);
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
  setjoblen(1);

  for (int i = 0; i < N; i++)
    while (childstats(pids[i], &st[i]) < 0)
      pause(1);
  for (int i = 0; i < N; i++)
    wait(0);

  for (int i = 0; i < N; i++) {
    printf("job %d: length=%d start=%ld finish=%ld waiting=%ld runs=%d, runnable=%ld\n", i + 1,
           work[i], st[i].first_run - st[0].arrival,
           st[i].completion - st[0].arrival,
           st[i].completion - st[i].arrival - st[i].duration,
           st[i].context_switches, st[i].runnable_time);
    if (st[i].context_switches != 1)
      once_ok = 0;

    for (int j = 0; j < N; j++) {
      int before = work[i] < work[j] || (work[i] == work[j] && i < j);
      if (before && st[i].completion > st[j].first_run)
        order_ok = 0;
    }
  }

  printf("shortest first, ties by arrival: %s\n", order_ok ? "PASS" : "FAIL");
  printf("no preemption: %s\n", once_ok ? "PASS" : "FAIL");
  exit(0);
}
