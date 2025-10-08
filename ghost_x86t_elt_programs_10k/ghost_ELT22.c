#include <stdio.h>
#include <stdlib.h>
#include <unistd.h>
#include <pthread.h>
#include <stdarg.h>
#include <time.h>
#include <stdbool.h>
#include <signal.h>
#include <fcntl.h>
#include <sys/shm.h>
#include <sys/wait.h>

#include <sys/mman.h>

#include <sys/stat.h>

#define CHARS_ON_PAGE 4096
#define INTS_ON_PAGE 1024
#define CHARS_ON_CACHELINE 64
#define INTS_ON_CACHELINE 16
#define MAX_THREADS 32
#define ITERATIONS 10000
#define ELT_THREADS 3
#define RAM_SIZE 8589934592
#define NUM_CORES 4

// shared memory
int *x;
int *y;
int *z[RAM_SIZE/2/INTS_ON_PAGE];
int *outputs;
static int test_number = 22;
pthread_barrier_t barr;
int shmid;
int shmid2;
int *print_counter;
int *kill_sig;
int child_counter;
key_t key = 12345;
key_t kill_key = 6789;
bool pretest = true;
bool stress = true;

void *T0(void *vargp)
{
	// Get access index
	int access_index = (intptr_t) vargp;

	if (pretest)
	{
		// pretest - 100 iterations as in Jake's OOPSLA paper
		int num_pages = RAM_SIZE/2/INTS_ON_PAGE;
		for (int k = 0; k < 100; k++)
		{
			int ptr = rand() % num_pages;
			int index = rand() % INTS_ON_PAGE;
			int result = z[ptr][index];
		}
	}

	pthread_barrier_wait(&barr);

	// assembly syntax: $ indicates number, % refers to parameters, first set after : is output, second set is input, third set is "clobber" (cc for flags, memory for memory changes)
	asm volatile("movl %[x_mem],%[eax]\n" : [eax] "=&r" (outputs[0]) : [x_mem] "m" (x[access_index]) : "memory");
	asm volatile("movl %[x_mem],%[ebx]\n" : [ebx] "=&r" (outputs[1]) : [x_mem] "m" (x[access_index]) : "memory");
	return NULL;
}

void *T1(void *vargp)
{
	// Get access index
	int access_index = (intptr_t) vargp;

	if (pretest)
	{
		// pretest - 100 iterations as in Jake's OOPSLA paper
		int num_pages = RAM_SIZE/2/INTS_ON_PAGE;
		for (int k = 0; k < 100; k++)
		{
			int ptr = rand() % num_pages;
			int index = rand() % INTS_ON_PAGE;
			int result = z[ptr][index];
		}
	}

	pthread_barrier_wait(&barr);

	// assembly syntax: $ indicates number, % refers to parameters, first set after : is output, second set is input, third set is "clobber" (cc for flags, memory for memory changes)
	asm volatile("movl $3,%[x_mem]\n" : [x_mem] "=m" (x[access_index]) : : "memory");
	return NULL;
}

void *T2(void *vargp)
{
	// Get access index
	int access_index = (intptr_t) vargp;

	if (pretest)
	{
		// pretest - 100 iterations as in Jake's OOPSLA paper
		int num_pages = RAM_SIZE/2/INTS_ON_PAGE;
		for (int k = 0; k < 100; k++)
		{
			int ptr = rand() % num_pages;
			int index = rand() % INTS_ON_PAGE;
			int result = z[ptr][index];
		}
	}

	pthread_barrier_wait(&barr);

	// assembly syntax: $ indicates number, % refers to parameters, first set after : is output, second set is input, third set is "clobber" (cc for flags, memory for memory changes)
	asm volatile("movl $4,%[x_mem]\n" : [x_mem] "=m" (x[access_index]) : : "memory");
	return NULL;
}

void ELT(int iter)
{
	pthread_barrier_init(&barr, NULL, ELT_THREADS);

	int access_index = iter*INTS_ON_CACHELINE;

	outputs = (int *) malloc(2*sizeof(int));

	shmid = shmget(key, sizeof(int), 0666 | IPC_CREAT);
	print_counter = (int *) shmat(shmid, 0, 0);

	pthread_t t[ELT_THREADS];
	int thread_order[ELT_THREADS];
	bool elt_thread_order[ELT_THREADS];
	int elt_index = ELT_THREADS;

	for (int k = 0; k < ELT_THREADS; k++)
	{
		thread_order[k] = ELT_THREADS;
		elt_thread_order[k] = 0;
	}

	for (int k = 0; k < ELT_THREADS; k++)
	{
		do {
			elt_index = rand() % ELT_THREADS;
		} while (elt_thread_order[elt_index]);
		thread_order[elt_index] = k;
		elt_thread_order[elt_index] = 1;
	}

	for (int k = 0; k < ELT_THREADS; k++)
	{
		if (thread_order[k] == 0)
		{
			pthread_create(&t[0], NULL, T0, (void *) (intptr_t) access_index);
		}
		else if (thread_order[k] == 1)
		{
			pthread_create(&t[1], NULL, T1, (void *) (intptr_t) access_index);
		}
		else if (thread_order[k] == 2)
		{
			pthread_create(&t[2], NULL, T2, (void *) (intptr_t) access_index);
		}
		else
		{
			return;
		}
	}

	for (int k = 0; k < ELT_THREADS; k++)
	{
		pthread_join(t[k], NULL);
	}

	while(*print_counter != iter);

	printf("Iter %d\n", iter);
	fflush(stdout);
	printf("Outputs:");
	fflush(stdout);
	for (int k = 0; k < 2; k++)
	{
		printf(" %d", outputs[k]);
		fflush(stdout);
	}
	printf("\n");
	fflush(stdout);

	printf("Final data values: %d %d\n", x[access_index], y[access_index]);
	fflush(stdout);

	*print_counter += 1;
	shmdt(print_counter);
	exit(0);
}

void rand_access(void *vargp)
{
	shmid2 = shmget(kill_key, sizeof(int), 0666 | IPC_CREAT);
	kill_sig = (int *) shmat(shmid2, 0, 0);
	int num_pages = RAM_SIZE/2/INTS_ON_PAGE;

	while (!*kill_sig)
	{
		int ptr = rand() % num_pages;
		int index = rand() % INTS_ON_PAGE;
		int result = z[ptr][index];
	}

	shmdt(kill_sig);
	return;
}

void initialize_extra_array(int** array)
{
	int num_pages = RAM_SIZE/2/INTS_ON_PAGE;
	for (int i = 0; i < num_pages; i++)
	{
		array[i] = (int *) malloc(INTS_ON_PAGE*sizeof(int));
		for (int j = 0; j < INTS_ON_PAGE; j++)
		{
			array[i][j] = i+5;
		}
	}

	return;
}

int main(int argc, char const *argv[])
{
	shmid = shmget(key, sizeof(int), 0666 | IPC_CREAT);
	print_counter = (int *) shmat(shmid, 0, 0);
	*print_counter = 0;

	shmid2 = shmget(kill_key, sizeof(int), 0666 | IPC_CREAT);
	kill_sig = (int *) shmat(shmid2, 0, 0);
	*kill_sig = 0;

	srand(time(0));

	initialize_extra_array(z);

	const char *x_filepath = argv[1];
	const char *y_filepath = argv[2];

	int x_fd = open(x_filepath, O_RDWR);
	if (x_fd < 0)
	{
		printf("%s failed to open.\n", x_filepath);
		fflush(stdout);
		return 1;
	}

	int y_fd = open(y_filepath, O_RDWR);
	if (y_fd < 0)
	{
		printf("%s failed to open.\n", y_filepath);
		fflush(stdout);
		return 1;
	}

	struct stat x_stats, y_stats;
	int err = fstat(x_fd, &x_stats);
	if (err < 0)
	{
		printf("%s stats not found.\n", x_filepath);
		fflush(stdout);
		return 2;
	}
	err = fstat(y_fd, &y_stats);
	if (err < 0)
	{
		printf("%s stats not found.\n", y_filepath);
		fflush(stdout);
		return 2;
	}

	x = mmap(NULL, x_stats.st_size, PROT_READ|PROT_WRITE, MAP_SHARED, x_fd, 0);
	if (x == MAP_FAILED)
	{
		printf("%s failed mmap.\n", x_filepath);
		fflush(stdout);
		return 3;
	}

	y = mmap(NULL, y_stats.st_size, PROT_READ|PROT_WRITE, MAP_SHARED, y_fd, 0);
	if (y == MAP_FAILED)
	{
		printf("%s failed mmap.\n", y_filepath);
		fflush(stdout);
		return 3;
	}

	printf("Hello from user ELT#%d.\n", test_number);
	fflush(stdout);

	int stress_processes = 1;
	printf("Number of stress processes: %d\n", stress_processes);
	fflush(stdout);

	pid_t p[stress_processes];
	int pcounter = 0;

	if (stress)
	{
		for (int k = 0; k < stress_processes; k++)
		{
			pid_t fork_retval = fork();
			if (fork_retval == 0)
			{
				rand_access(NULL);
				return 0;
			}
			else
			{
				p[pcounter] = fork_retval;
				pcounter++;
			}
		}
	}

	int status = 0;
	child_counter = 0;
	for (int j = 0; j < ITERATIONS; j++)
	{
		pid_t elt_retval = fork();
		if (elt_retval == 0)
		{
			ELT(child_counter);
			return 0;
		}
		else
		{
			child_counter += 1;
		}
		if (child_counter > 2)
		{
			wait(&status);
		}
	}

	while(*print_counter != child_counter);

	if (stress)
	{
		*kill_sig = 1;
	}

	printf("Completed user ELT#%d.\n", test_number);
	fflush(stdout);

	shmdt(print_counter);

	munmap(x, x_stats.st_size);
	munmap(y, y_stats.st_size);

	close(x_fd);
	close(y_fd);

	for (int i = 0; i < sizeof(z)/sizeof(int*); i++)
	{
		free(z[i]);
	}

	return 0;
}
