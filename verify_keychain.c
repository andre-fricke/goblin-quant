// Disposable signed parent for macOS CI. Inherit only the fixture's test pipes.
#include <spawn.h>
#include <sys/wait.h>
#include <unistd.h>
int main(int argc, char **argv) {
    if (argc != 3) return 2;
    pid_t pid;
    char *env[] = {NULL};
    if (posix_spawn(&pid, argv[1], NULL, NULL, argv+1, env)) return 3;
    int status;
    if (waitpid(pid, &status, 0) != pid || !WIFEXITED(status)) return 4;
    return WEXITSTATUS(status);
}
