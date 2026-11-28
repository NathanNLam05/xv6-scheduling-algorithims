# Team Project Milestone 3
## Scheduling Algorithm Implementation 
These are the docs for Venkatraman Varatharajan, who will be implementing and tracking the Completely Fair Scheduler.

## Due: Wed Dec 2, 2026 11:59pm

## Files Overview
- ../kernel/redblack.c
- ../user/redblacktest.c


Weight: 30% (25% Individual + 5% Teamwork)

This is primarily an individual milestone. The goal is for each student to implement their assigned scheduling algorithm in xv6 and demonstrate that it works correctly.

By the end of this milestone, each student should have a working scheduler, test programs demonstrating its behavior, and an understanding of how their implementation affects process scheduling.

 

Implementing Your Scheduler

Each student should implement the scheduling algorithm assigned to them in Milestone 1, replacing xv6's default Round Robin scheduling policy.

Your implementation may require modifying kernel data structures, scheduling logic, or adding system calls. You should be able to explain your design decisions and how your scheduler determines which process runs next.

Your implementation must preserve existing xv6 functionality, including the performance measurement infrastructure developed in Milestone 2. All code should be well-structured and appropriately commented.

 

Test Programs

Create user-level test programs to demonstrate that your scheduling algorithm works correctly. Your tests should demonstrate the expected scheduling behavior, not simply that xv6 runs.

For example, Lottery Scheduling should demonstrate that processes receive CPU time approximately proportional to their assigned tickets. 

You should be able to explain your results and why they demonstrate correct scheduling behavior.

All tests must run using one CPU, as in Milestone 2. You may experiment with multiple CPUs, but this is not required.

You do not need extensive performance comparisons yet. These will be completed in Milestone 4.

GitHub Collaboration

Each student should develop their scheduler on a separate branch in the team's GitHub repository. Once your implementation is ready, create a pull request for review by another team member.

Keep your branches, commits, and pull requests accessible for evaluating individual contributions and teamwork. You do not need to merge different schedulers into a single branch, but each implementation must remain independently accessible and runnable.

If you are working alone, you should maintain meaningful commit histories and separate development branches. Peer review is not required.

 

Deliverables

Each student must submit one PDF containing:

    Technical Report (400–600 words): Write a brief technical report describing the design choices you made during your implementation. This could include, but is not limited to, your choice of data structures, how your decisions affect the implementation and behavior of the scheduler, assumptions you made, and limitations or trade-offs you considered. You may also discuss the design of your test programs, expected results, observations from your tests, and challenges you encountered and how you addressed them.
    You do not need to explain individual lines of code, but rather provide a high-level overview of your implementation and how the system works as a whole. Focus on your scheduling algorithm rather than repeating the measurement infrastructure developed in Milestone 2.
    Your report should be written as a formal academic document, similar to an essay, using coherent paragraphs rather than a collection of bullet points. This section should be suitable for inclusion in your final report with minimal edits. Diagrams and tables are encouraged where appropriate and do not count toward the word limit.
    Execution Instructions: Explain how to compile and run your scheduler and test programs. Your code must compile and run on an Ubuntu machine using the provided instructions, without undocumented modifications, and produce the expected output described in your report or accompanying graphs.
    Test Results: Include screenshots of your test programs running in xv6, showing relevant performance metrics. Briefly explain how the results demonstrate correct scheduling behavior. This explanation should be included in your technical report.
    GitHub Repository: Provide a link to your team's GitHub repository, identifying the branch or commit containing your implementation and test programs. Keep all relevant branches and pull requests accessible for evaluation.

    

Milestone 3 Grading Rubric (30 Points)

    Algorithm Implementation (7 points)
    Technical Report (7 points)
    Compilation and Execution (6 points)
    Test Programs (5 points)
    GitHub Collaboration (5 points)
