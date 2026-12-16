// Unified benchmark running the same mixed workload across all 6 scheduling
// algorithms (0=RR, 1=SJF, 2=FIFO, 3=LOTTERY, 4=CFS, 5=MLFQ) and printing
// per-process metrics for logfile.txt / stats.py.

#include "kernel/types.h"
#include "kernel/stat.h"
#include "user/user.h"

#define N 6

struct procstats {
  uint64 arrival;
  uint64 first_run;
  uint64 duration;
  uint64 completion;
  uint64 runnable_time;
  int context_switches;
};

static const int work[N] = {160000000, 6000000,   100000000,
                            3000000,   140000000, 15000000};
static const int tickets[N] = {10, 100, 50, 200, 5, 80};
static const int nices[N] = {5, -5, 0, -10, 10, 0};

struct algo_info {
  int id;
  const char *name;
};

static const struct algo_info algos[] = {
  {SCHED_RR, "RR"},           {SCHED_SJF, "SJF"}, {SCHED_FIFO, "FIFO"},
  {SCHED_LOTTERY, "LOTTERY"}, {SCHED_CFS, "CFS"}, {SCHED_MLFQ, "MLFQ"},
};

static void
run_algo(const struct algo_info *algo)
{
  int pids[N];
  struct procstats st[N];

  if (setsched(algo->id) < 0) {
    printf("schedbench: setsched(%d) failed\n", algo->id);
    exit(1);
  }

  for (int i = 0; i < N; i++) {
    if (algo->id == SCHED_SJF)
      setjoblen(work[i]);
    if (algo->id == SCHED_LOTTERY)
      settickets(tickets[i]);

    pids[i] = fork();
    if (pids[i] < 0) {
      printf("schedbench: fork failed\n");
      exit(1);
    }
    if (pids[i] == 0) {
      if (algo->id == SCHED_CFS)
        nice(nices[i]);

      for (volatile int j = 0; j < work[i]; j++) {
      }
      exit(0);
    }
  }

  setjoblen(1);
  settickets(1);

  for (int i = 0; i < N; i++) {
    while (childstats(pids[i], &st[i]) < 0)
      pause(1);
  }
  for (int i = 0; i < N; i++)
    wait(0);

  for (int i = 0; i < N; i++) {
    printf("algo=%s pid=%d workload=%d arrival=%ld first_run=%ld duration=%ld "
           "completion=%ld context_switches=%d runnable=%ld\n",
           algo->name, pids[i], work[i], st[i].arrival, st[i].first_run,
           st[i].duration, st[i].completion, st[i].context_switches, st[i].runnable_time);
  }
}

int
main(void)
{
  int num_algos = sizeof(algos) / sizeof(algos[0]);
  for (int i = 0; i < num_algos; i++)
    run_algo(&algos[i]);

  setsched(SCHED_RR);
  printf("schedbench: DONE\n");
  exit(0);
}
