#include <stdio.h>
#include <stdlib.h>
#include <unistd.h>
#include <stdarg.h>
#include <stdbool.h>
#include <limits.h>

#define CHARS_ON_PAGE 4096
#define INTS_ON_PAGE 1024
#define RAM_SIZE 8589934592
#define CHARS_ON_CACHELINE 64
#define INTS_ON_CACHELINE 16
#define ITERATIONS 10000

int main(int argc, char const *argv[])
{
    FILE *a, *b, *c, *d;
    int file_len = INTS_ON_PAGE;
    int min_ints_for_elts = ITERATIONS*INTS_ON_CACHELINE;
    if (INTS_ON_PAGE < min_ints_for_elts)
    {
        file_len = min_ints_for_elts;
    }

    a = fopen("a_init.txt", "w");
    int out = 1;
    for (int i = 0; i < file_len; i++)
    {
        fwrite(&out, sizeof(int), 1, a);
    }
    fclose(a);

    b = fopen("b_init.txt", "w");
    out = 2;
    for (int i = 0; i < file_len; i++)
    {
        fwrite(&out, sizeof(int), 1, b);
    }
    fclose(b);

    c = fopen("c_init.txt", "w");
    out = 3;
    for (int i = 0; i < file_len; i++)
    {
        fwrite(&out, sizeof(int), 1, c);
    }
    fclose(c);

    d = fopen("d_init.txt", "w");
    out = 4;
    for (int i = 0; i < file_len; i++)
    {
        fwrite(&out, sizeof(int), 1, d);
    }
    fclose(d);

    // int z_pages = (RAM_SIZE*2)/CHARS_ON_PAGE;
    // z = fopen("z.txt", "w");
    // for (int i = 0; i < z_pages; i++)
    // {
    //     for (int j = 0; j < CHARS_ON_PAGE; j++)
    //     {
    //         fputc('9', z);
    //     }
    // }
    // fclose(z);

    return 0;
}