// Check the CFS scheduler with childstats().
//
// Four CPU-bound children are forked with different nice values.  They all
// spin until the same uptime() deadline, so each gets an equal opportunity
// to run.  childstats() is then used (before wait() reaps the children) to
// check that
//   1. every child actually ran, and
//   2. equal nice values get roughly equal CPU time, while
//   3. a lower nice value gets more CPU time than a higher one.

#include "kernel/types.h"
#include "kernel/stat.h"
#include "user/user.h"

// Keep this in sync with struct procstats in kernel/proc.c.  user/user.h
// only forward-declares the type.
struct procstats {
  uint64 arrival;
  uint64 first_run;
  uint64 duration;
  uint64 completion;
  uint64 runnable_time;
  int context_switches;
};

#define NCHILD 4
#define WINDOW 30      // in ticks (one tick is about 100 ms)
#define MAX_POLLS 50

static const int nicevals[NCHILD] = {0, 0, -5, 5};

static int failures;

static void
check(int ok, const char *what)
{
  printf("%s: %s\n", what, ok ? "OK" : "FAILED");
  if (!ok)
    failures++;
}

static void
child(int niceval, int start)
{
  // A bad nice() return means the syscall is not working.
  if (nice(niceval) != 0)
    exit(2);

  // CPU-bound workload: keep making system calls until the common
  // deadline.  Timer interrupts will preempt the child periodically.
  while (uptime() - start < WINDOW)
    ;

  exit(0);
}

int
main(void)
{
  int pids[NCHILD];
  struct procstats stats[NCHILD];
  int status;

  if (setsched(SCHED_CFS) < 0) {
    printf("cfstest: setsched failed\n");
    exit(1);
  }

  int start = uptime();

  printf("cfstest: running %d children for %d ticks\n", NCHILD, WINDOW);

  for (int i = 0; i < NCHILD; i++) {
    pids[i] = fork();
    if (pids[i] < 0) {
      printf("cfstest: fork failed\n");
      exit(1);
    }
    if (pids[i] == 0)
      child(nicevals[i], start);
  }

  // Stay off the CPU while the children run.
  pause(WINDOW + 5);

  // childstats() only works while a child is still a zombie, so collect
  // every result before calling wait().
  for (int i = 0; i < NCHILD; i++) {
    int polls;
    for (polls = 0; polls < MAX_POLLS; polls++) {
      if (childstats(pids[i], &stats[i]) == 0)
        break;
      pause(1);
    }
    if (polls == MAX_POLLS) {
      printf("cfstest: childstats(%d) never found a zombie\n", pids[i]);
      failures++;
    }
  }

  for (int i = 0; i < NCHILD; i++) {
    if (wait(&status) < 0 || status != 0) {
      printf("cfstest: child %d did not exit cleanly\n", pids[i]);
      failures++;
    }
  }

  for (int i = 0; i < NCHILD; i++) {
    printf("pid=%d nice=%d arrival=%ld first_run=%ld duration=%ld "
       "completion=%ld switches=%d runnable=%ld\n",
       pids[i], nicevals[i], stats[i].arrival, stats[i].first_run,
       stats[i].duration, stats[i].completion, stats[i].context_switches,
       stats[i].runnable_time);
  }

  // Basic sanity: every child was scheduled and accumulated CPU time.
  int sane = 1;
  for (int i = 0; i < NCHILD; i++) {
    if (stats[i].first_run < stats[i].arrival ||
        stats[i].completion < stats[i].first_run ||
        stats[i].duration <= 0 || stats[i].context_switches < 1)
      sane = 0;
  }
  check(sane, "all children were scheduled");

  // Two children with the same nice value should get a comparable share.
  int d0 = stats[0].duration, d1 = stats[1].duration;
  int diff = d0 > d1 ? d0 - d1 : d1 - d0;
  check(diff <= (d0 > d1 ? d0 : d1) / 3,
        "equal nice values get similar CPU time");

  // nice -5 has weight 3121 vs 335 for nice 5, so it should get much
  // more CPU time over the same interval.
  check(stats[2].duration > stats[3].duration * 2,
        "lower nice value gets more CPU time");
  check(stats[2].duration > d0 && stats[2].duration > d1,
        "nice -5 beats nice 0");

  if (failures == 0)
    printf("cfstest: PASS\n");
  else
    printf("cfstest: FAIL (%d checks failed)\n", failures);

  exit(failures == 0 ? 0 : 1);
}
