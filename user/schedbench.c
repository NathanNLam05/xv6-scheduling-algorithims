// Unified benchmark suite running multiple workload scenarios across all 6
// scheduling algorithms (0=RR, 1=SJF, 2=FIFO, 3=LOTTERY, 4=CFS, 5=MLFQ).
// Usage: schedbench [testname]  (runs all tests if no argument given)

#include "kernel/types.h"
#include "kernel/stat.h"
#include "user/user.h"

#define MAX_PROCS 26

struct procstats {
  uint64 arrival;
  uint64 first_run;
  uint64 duration;
  uint64 completion;
  uint64 runnable_time;
  int context_switches;
};

struct algo_info {
  int id;
  const char *name;
};

static const struct algo_info algos[] = {
  {SCHED_RR,      "RR"},
  {SCHED_SJF,     "SJF"},
  {SCHED_FIFO,    "FIFO"},
  {SCHED_LOTTERY, "LOTTERY"},
  {SCHED_CFS,     "CFS"},
  {SCHED_MLFQ,    "MLFQ"},
};

struct job_spec {
  int work;
  int tickets;
  int nice;
  int io_rounds;    // 0 = CPU-bound; >0 = io_rounds iterations of (work + pause(2))
  int job_len_hint; // 0 = use total_work; >0 = explicit setjoblen() hint
};

static int child_pids[MAX_PROCS];
static struct procstats child_st[MAX_PROCS];

static int
job_total_work(const struct job_spec *job)
{
  return job->io_rounds > 0 ? job->work * job->io_rounds : job->work;
}

static int
job_len_value(const struct job_spec *job)
{
  int total_work = job_total_work(job);
  int len = job->job_len_hint > 0 ? job->job_len_hint : total_work;
  return len > 0 ? len : 1;
}

static int
job_tickets_value(const struct job_spec *job)
{
  return job->tickets > 0 ? job->tickets : 1;
}

static void
print_scenario_results(const char *test_name, const struct algo_info *algo,
                       const struct job_spec *jobs, int n)
{
  for (int i = 0; i < n; i++) {
    int reported_work = job_total_work(&jobs[i]);
    int job_len = job_len_value(&jobs[i]);
    int tickets = job_tickets_value(&jobs[i]);
    printf("test=%s algo=%s pid=%d workload=%d arrival=%ld first_run=%ld "
           "duration=%ld completion=%ld context_switches=%d runnable=%ld "
           "job_length=%d nice=%d tickets=%d\n",
           test_name, algo->name, child_pids[i], reported_work,
           child_st[i].arrival, child_st[i].first_run, child_st[i].duration,
           child_st[i].completion, child_st[i].context_switches,
           child_st[i].runnable_time, job_len, jobs[i].nice, tickets);
  }
}

static void
run_scenario_on_algo(const char *test_name, const struct algo_info *algo,
                     const struct job_spec *jobs, int n)
{
  if (setsched(algo->id) < 0) {
    printf("schedbench: setsched(%d) failed\n", algo->id);
    exit(1);
  }

  for (int i = 0; i < n; i++) {
    if (algo->id == SCHED_SJF)
      setjoblen(job_len_value(&jobs[i]));
    if (algo->id == SCHED_LOTTERY)
      settickets(job_tickets_value(&jobs[i]));

    child_pids[i] = fork();
    if (child_pids[i] < 0) {
      printf("schedbench: fork failed in %s\n", test_name);
      exit(1);
    }
    if (child_pids[i] == 0) {
      if (algo->id == SCHED_CFS)
        nice(jobs[i].nice);

      if (jobs[i].io_rounds > 0) {
        for (int r = 0; r < jobs[i].io_rounds; r++) {
          for (volatile int j = 0; j < jobs[i].work; j++) {
          }
          pause(2);
        }
      } else {
        for (volatile int j = 0; j < jobs[i].work; j++) {
        }
      }
      exit(0);
    }
  }

  setjoblen(1);
  settickets(1);

  for (int i = 0; i < n; i++) {
    while (childstats(child_pids[i], &child_st[i]) < 0)
      pause(1);
  }
  for (int i = 0; i < n; i++)
    wait(0);

  print_scenario_results(test_name, algo, jobs, n);
}

static void
run_scenario(const char *test_name, const struct job_spec *jobs, int n)
{
  int num_algos = sizeof(algos) / sizeof(algos[0]);
  for (int i = 0; i < num_algos; i++)
    run_scenario_on_algo(test_name, &algos[i], jobs, n);
}

// 1. Mixed variety workload (6 processes) - also shows FIFO convoy effect
static const struct job_spec mixed_jobs[6] = {
  {160000000, 10,  5,   0, 0},
  {6000000,   100, -5,  0, 0},
  {100000000, 50,  0,   0, 0},
  {3000000,   200, -10, 0, 0},
  {140000000, 20,  10,  0, 0},
  {15000000,  80,  0,   0, 0},
};

// 2. All identical parameters (6 processes)
static const struct job_spec uniform_jobs[6] = {
  {50000000, 10, 0, 0, 0},
  {50000000, 10, 0, 0, 0},
  {50000000, 10, 0, 0, 0},
  {50000000, 10, 0, 0, 0},
  {50000000, 10, 0, 0, 0},
  {50000000, 10, 0, 0, 0},
};

// 3. Widespread niceness (-20..19), job lengths, and ticket weights (8 processes)
static const struct job_spec widespread_jobs[8] = {
  {150000000, 1,    19,  0, 0},
  {2000000,   1000, -20, 0, 0},
  {120000000, 5,    12,  0, 0},
  {8000000,   500,  -15, 0, 0},
  {90000000,  15,   5,   0, 0},
  {20000000,  250,  -10, 0, 0},
  {60000000,  50,   0,   0, 0},
  {40000000,  100,  -5,  0, 0},
};

// 4. Two competing processes (2 processes)
static const struct job_spec twoprocs_jobs[2] = {
  {180000000, 10,  10,  0, 0},
  {20000000,  100, -10, 0, 0},
};

// 5. I/O-bound (sleeping) + CPU-bound mix (6 processes)
static const struct job_spec iobound_jobs[6] = {
  {150000000, 10,  5,  0, 0},
  {2000000,   50,  -5, 6, 0},
  {140000000, 10,  5,  0, 0},
  {2000000,   50,  -5, 6, 0},
  {120000000, 10,  5,  0, 0},
  {2000000,   50,  -5, 6, 0},
};

// 6. Different ticket ratios with equal CPU work (5 processes: 1:2:10:50:200)
static const struct job_spec ticketratios_jobs[5] = {
  {80000000, 1,   0, 0, 0},
  {80000000, 2,   0, 0, 0},
  {80000000, 10,  0, 0, 0},
  {80000000, 50,  0, 0, 0},
  {80000000, 200, 0, 0, 0},
};

// 7. 26 processes with varied workloads, tickets, and niceness
static struct job_spec many26_jobs[26];

static void
init_many26(void)
{
  static const int work_table[8] = {
    2000000, 4000000, 6000000, 8000000,
    10000000, 12000000, 16000000, 20000000,
  };
  static const int ticket_table[5] = {1, 5, 10, 50, 100};
  static const int nice_table[7] = {-15, -10, -5, 0, 5, 10, 15};

  for (int i = 0; i < 26; i++) {
    many26_jobs[i].work = work_table[(i * 3) % 8];
    many26_jobs[i].tickets = ticket_table[i % 5];
    many26_jobs[i].nice = nice_table[i % 7];
    many26_jobs[i].io_rounds = 0;
    many26_jobs[i].job_len_hint = 0;
  }
}

// 8. RR worst-case: 10 identical CPU-bound jobs stretched simultaneously
static const struct job_spec rr_worst_jobs[10] = {
  {40000000, 10, 0, 0, 0},
  {40000000, 10, 0, 0, 0},
  {40000000, 10, 0, 0, 0},
  {40000000, 10, 0, 0, 0},
  {40000000, 10, 0, 0, 0},
  {40000000, 10, 0, 0, 0},
  {40000000, 10, 0, 0, 0},
  {40000000, 10, 0, 0, 0},
  {40000000, 10, 0, 0, 0},
  {40000000, 10, 0, 0, 0},
};

// 9. SJF worst-case: mispredicted long job (hint=1) blocks 5 tiny jobs
static const struct job_spec sjf_worst_jobs[6] = {
  {160000000, 10,  5,   0, 1},
  {2000000,   100, -10, 0, 2000000},
  {2000000,   100, -10, 0, 2000000},
  {2000000,   100, -10, 0, 2000000},
  {2000000,   100, -10, 0, 2000000},
  {2000000,   100, -10, 0, 2000000},
};

// 10. Lottery worst-case: 10000:1 ticket skew starves 5 tiny jobs behind a hog
static const struct job_spec lottery_worst_jobs[6] = {
  {160000000, 10000, 5,   0, 0},
  {3000000,   1,     -10, 0, 0},
  {3000000,   1,     -10, 0, 0},
  {3000000,   1,     -10, 0, 0},
  {3000000,   1,     -10, 0, 0},
  {3000000,   1,     -10, 0, 0},
};

// 11. CFS worst-case: nice=19 job runs 1 tick then starves behind four nice=-20 hogs
static const struct job_spec cfs_worst_jobs[5] = {
  {35000000, 100, 19,  0, 0},
  {80000000, 10,  -20, 0, 0},
  {80000000, 10,  -20, 0, 0},
  {80000000, 10,  -20, 0, 0},
  {80000000, 10,  -20, 0, 0},
};

// 12. MLFQ worst-case: job 0 demotes to queue 1, then sequential <4-tick jobs
//     monopolize queue 0 while total ticks stay below PRIORITY_BOOST_INTERVAL.
static const struct job_spec mlfq_worst_jobs[6] = {
  {1750000000, 10, 0, 0, 0},
  {70000000,   10, 0, 0, 0},
  {70000000,   10, 0, 0, 0},
  {70000000,   10, 0, 0, 0},
  {70000000,   10, 0, 0, 0},
  {70000000,   10, 0, 0, 0},
};

static void
run_mlfq_worst(void)
{
  int num_algos = sizeof(algos) / sizeof(algos[0]);
  for (int a = 0; a < num_algos; a++) {
    const struct algo_info *algo = &algos[a];
    if (setsched(algo->id) < 0) {
      printf("schedbench: setsched(%d) failed\n", algo->id);
      exit(1);
    }

    if (algo->id == SCHED_SJF)
      setjoblen(job_len_value(&mlfq_worst_jobs[0]));
    if (algo->id == SCHED_LOTTERY)
      settickets(job_tickets_value(&mlfq_worst_jobs[0]));

    child_pids[0] = fork();
    if (child_pids[0] < 0) {
      printf("schedbench: fork failed in mlfq_worst\n");
      exit(1);
    }
    if (child_pids[0] == 0) {
      if (algo->id == SCHED_CFS)
        nice(mlfq_worst_jobs[0].nice);
      for (volatile int j = 0; j < mlfq_worst_jobs[0].work; j++) {
      }
      exit(0);
    }

    // Allow job 0 (>32 ticks) to demote in MLFQ before queue-0 jobs arrive.
    pause(35);

    for (int k = 1; k < 6; k++) {
      if (algo->id == SCHED_SJF)
        setjoblen(job_len_value(&mlfq_worst_jobs[k]));
      if (algo->id == SCHED_LOTTERY)
        settickets(job_tickets_value(&mlfq_worst_jobs[k]));

      child_pids[k] = fork();
      if (child_pids[k] < 0) {
        printf("schedbench: fork failed in mlfq_worst\n");
        exit(1);
      }
      if (child_pids[k] == 0) {
        if (algo->id == SCHED_CFS)
          nice(mlfq_worst_jobs[k].nice);
        for (volatile int j = 0; j < mlfq_worst_jobs[k].work; j++) {
        }
        exit(0);
      }
      while (childstats(child_pids[k], &child_st[k]) < 0)
        pause(1);
    }

    setjoblen(1);
    settickets(1);

    while (childstats(child_pids[0], &child_st[0]) < 0)
      pause(1);
    for (int i = 0; i < 6; i++)
      wait(0);

    print_scenario_results("mlfq_worst", algo, mlfq_worst_jobs, 6);
  }
}

int
main(int argc, char *argv[])
{
  init_many26();

  const char *filter = argc > 1 ? argv[1] : 0;

  if (!filter || strcmp(filter, "mixed") == 0)
    run_scenario("mixed", mixed_jobs, 6);
  if (!filter || strcmp(filter, "uniform") == 0)
    run_scenario("uniform", uniform_jobs, 6);
  if (!filter || strcmp(filter, "widespread") == 0)
    run_scenario("widespread", widespread_jobs, 8);
  if (!filter || strcmp(filter, "twoprocs") == 0)
    run_scenario("twoprocs", twoprocs_jobs, 2);
  if (!filter || strcmp(filter, "many26") == 0)
    run_scenario("many26", many26_jobs, 26);
  if (!filter || strcmp(filter, "iobound") == 0)
    run_scenario("iobound", iobound_jobs, 6);
  if (!filter || strcmp(filter, "ticketratios") == 0)
    run_scenario("ticketratios", ticketratios_jobs, 5);
  if (!filter || strcmp(filter, "rr_worst") == 0)
    run_scenario("rr_worst", rr_worst_jobs, 10);
  if (!filter || strcmp(filter, "sjf_worst") == 0)
    run_scenario("sjf_worst", sjf_worst_jobs, 6);
  if (!filter || strcmp(filter, "lottery_worst") == 0)
    run_scenario("lottery_worst", lottery_worst_jobs, 6);
  if (!filter || strcmp(filter, "cfs_worst") == 0)
    run_scenario("cfs_worst", cfs_worst_jobs, 5);
  if (!filter || strcmp(filter, "mlfq_worst") == 0)
    run_mlfq_worst();

  setsched(SCHED_RR);
  printf("schedbench: DONE\n");
  exit(0);
}
