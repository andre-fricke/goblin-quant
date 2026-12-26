// One short-lived process per operation. No arbitrary service, path or caller.
#import <Foundation/Foundation.h>
#import <Security/Security.h>
#include <libproc.h>
#include <unistd.h>
#include <sys/stat.h>

static bool authorized(void) {
    pid_t pid = getppid();
    if (pid <= 1) return false;
    char parent[PROC_PIDPATHINFO_MAXSIZE], child[PROC_PIDPATHINFO_MAXSIZE];
    if (proc_pidpath(pid, parent, sizeof(parent)) <= 0 ||
        proc_pidpath(getpid(), child, sizeof(child)) <= 0) return false;
    NSString *expected = [[[NSString stringWithUTF8String:child] stringByDeletingLastPathComponent]
                          stringByAppendingPathComponent:@"GoblinQuant"];
    if (![expected isEqualToString:[NSString stringWithUTF8String:parent]]) return false;
    NSDictionary *attrs = @{(__bridge NSString *)kSecGuestAttributePid: @(pid)};
    SecCodeRef caller = NULL;
    SecRequirementRef rule = NULL;
    bool ok = SecRequirementCreateWithString(
        CFSTR("identifier \"com.goblinquant.desktop\" and certificate leaf = H\"" GQ_PIN "\""),
        kSecCSDefaultFlags, &rule) == errSecSuccess &&
        SecCodeCopyGuestWithAttributes(NULL, (__bridge CFDictionaryRef)attrs,
            kSecCSDefaultFlags, &caller) == errSecSuccess &&
        SecCodeCheckValidity(caller, kSecCSStrictValidate, rule) == errSecSuccess &&
        getppid() == pid;
    if (caller) CFRelease(caller);
    if (rule) CFRelease(rule);
    return ok;
}

static int operate(const char *op) {
    if (!authorized()) return 77;
    if (!strcmp(op, "check")) return 0;
    bool readOnly = !strcmp(op, "get"), save = !strcmp(op, "set");
    if (!readOnly && !save && strcmp(op, "delete")) return 64;
    struct stat input, output;
    if (fstat(0, &input) || !S_ISFIFO(input.st_mode) ||
        fstat(1, &output) || !S_ISFIFO(output.st_mode)) return 64;
    char raw[1025] = {0};
    size_t n = fread(raw, 1, sizeof(raw), stdin);
    if (ferror(stdin) || n == sizeof(raw) || (save ? (n < 12 ||
        memcmp(raw, "github_pat_", 11)) : n != 0)) return 64;
    for (size_t i = 0; i < n; ++i) if (raw[i] < 33 || raw[i] > 126) return 64;

    SecKeychainRef chain = NULL;
#ifdef GQ_TEST_CHAIN
    if (SecKeychainSetUserInteractionAllowed(false) ||
        SecKeychainOpen(GQ_TEST_CHAIN, &chain) || !chain) return 78;
    static const char service[] = "com.goblinquant.ci.fixture";
#else
    static const char service[] = "com.goblinquant.desktop.sync";
#endif
    static const char account[] = "andre-fricke/goblin-quant-data";
    SecKeychainItemRef item = NULL;
    UInt32 size = 0;
    void *data = NULL;
    OSStatus rc = SecKeychainFindGenericPassword(chain, sizeof(service)-1, service,
        sizeof(account)-1, account, readOnly ? &size : NULL, readOnly ? &data : NULL, &item);
    if (rc == errSecItemNotFound && save) {
        rc = SecKeychainAddGenericPassword(chain, sizeof(service)-1, service,
            sizeof(account)-1, account, (UInt32)n, raw, NULL);
    } else if (rc == errSecSuccess) {
        if (save) rc = SecKeychainItemModifyAttributesAndData(item, NULL, (UInt32)n, raw);
        else if (!readOnly) rc = SecKeychainItemDelete(item);
        else if (!data || !size || size > 1024 || !authorized() ||
                 fwrite(data, 1, size, stdout) != size || fflush(stdout)) rc = errSecParam;
    }
    for (size_t i = 0; i < n; ++i) ((volatile char *)raw)[i] = 0;
    if (data) SecKeychainItemFreeContent(NULL, data);
    if (item) CFRelease(item);
    if (chain) CFRelease(chain);
    return rc == errSecSuccess ? 0 : 1;
}

int main(int argc, char **argv) {
    @autoreleasepool { return argc == 2 ? operate(argv[1]) : 64; }
}
