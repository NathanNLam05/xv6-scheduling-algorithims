// Test for lottery algorithm. Checks that the scheduler is random by running
// th same test multiple times

#include "kernel/types.h"
#include "kernel/stat.h"
#include "user/user.h"

#define NUM_PROCESS 3
#define NUM_TEST 10

struct procstats {
  int arrival;
  int first_run;
  int duration;
  int completion;
  int context_switches;
};
void
print(const char *s)
{
  write(1, s, strlen(s));
}

void
lottery_test4(void)
{
    int pids[NUM_PROCESS];
    int workload[NUM_TEST][NUM_PROCESS] = {
        {500000000, 500000000, 500000000},
        {500000000, 500000000, 500000000},
        {500000000, 500000000, 500000000},
        {500000000, 500000000, 500000000},
        {500000000, 500000000, 500000000},
        {500000000, 500000000, 500000000},
        {500000000, 500000000, 500000000},
        {500000000, 500000000, 500000000},
        {500000000, 500000000, 500000000},
        {500000000, 500000000, 500000000}
    };
    int tickets[NUM_TEST][NUM_PROCESS] = {
        {1000, 10, 10}, 
        {1000, 10, 10}, 
        {1000, 10, 10}, 
        {1000, 10, 10}, 
        {1000, 10, 10}, 
        {1000, 10, 10}, 
        {1000, 10, 10}, 
        {1000, 10, 10}, 
        {1000, 10, 10}, 
        {1000, 10, 10} 
    };
    for (int r = 0; r < NUM_TEST; r++) {
        for (int n = 0; n < NUM_PROCESS; n++) {
            pids[n] = fork();
            if (pids[n] < 0) {
                print("Fork Failed\n");
                break;
            }
            if (pids[n] == 0) {
                settickets(tickets[r][n]);
                volatile uint64 x = 1;
                for (int m = 0; m < workload[r][n]; m++) x = x * 5423994372189u + 6795312318469u;

                // print("Child done\n");
                exit(0);
            }
        }
        pause(100);
        struct procstats results[10]; // = malloc(sizeof(struct procstats));

        // int fd = open("logfile.txt", -1);
        // if (fd < 0) exit(-1); 
        for (int i = 0; i < NUM_PROCESS; i++) {
            childstats(pids[i], &results[i]);
            wait(&pids[i]);
            struct procstats result = results[i];
            // fprintf(
            //     fd,
            //     "workload=%d, tickets=%d, arrival=%d first_run=%d duration=%d completion=%d context_switches=%d\n",
            //     workload[i], tickets[r][i], result.arrival, result.first_run, result.duration, result.completion,
            //     result.context_switches
            // );
            printf(
                "run=%d, workload=%d, tickets=%d, arrival=%d first_run=%d duration=%d completion=%d context_switches=%d\n",
                r, workload[r][i], tickets[r][i], result.arrival, result.first_run, result.duration, result.completion,
                result.context_switches
            );
            // close(fd);
        }
    }
    return;
}

int
main(void)
{
  lottery_test4();
  exit(0);
}
