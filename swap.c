// Exchange the two directory entries atomically on the same macOS volume.
#include <stdio.h>
#include <sys/attr.h>

int main(int argc, char **argv) {
    if (argc != 3) return 2;
    if (renamex_np(argv[1], argv[2], RENAME_SWAP) != 0) {
        perror("GoblinQuant swap");
        return 1;
    }
    return 0;
}
