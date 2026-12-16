// Example user program for the nice() syscall.
// Valid nice values are -20..19; anything else should return -1.
#include "kernel/types.h"
#include "kernel/stat.h"
#include "user/user.h"

int
main(void)
{
  setsched(SCHED_CFS);
  printf("nice(0)=%d\n", nice(0));
  printf("nice(19)=%d\n", nice(19));
  printf("nice(-20)=%d\n", nice(-20));
  printf("nice(20)=%d\n", nice(20));
  printf("nice(-21)=%d\n", nice(-21));
  exit(0);
}
