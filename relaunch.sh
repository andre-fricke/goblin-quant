# Called by the current app with positional parameters, never downloaded commands.
set -eu
parent=$1
app=$2
stage=$3
support=$4
token=$5
marker="$support/ready-$token"
[[ "$stage" == "${app%/*}"/.gq-update-* && "$app" == */GoblinQuant.app && "$token" =~ ^[a-f0-9]{32}$ ]] || exit 2
for ((i=0;i<300;i++)); do
    if ! kill -0 "$parent" 2>/dev/null; then break; fi
    sleep 0.1
done
if kill -0 "$parent" 2>/dev/null; then echo "Timed out waiting for exit"; exit 1; fi
restore() {
    echo "Update failed. Reopening original app."
    touch "$support/update-failed"
    /usr/bin/open -n "$app"
    exit 1
}
swap() { "$stage/swap" "$app" "$stage/GoblinQuant.app"; }
swap || restore
/usr/bin/open -n -W "$app" --args --update-ready "$token" &
launcher=$!
for ((i=0;i<360;i++)); do
    if [[ -f "$marker" ]]; then
        rm -f "$marker"
        rm -rf "$stage"
        exit 0
    fi
    if ! kill -0 "$launcher" 2>/dev/null; then
        swap || exit 1
        rm -rf "$stage"
        restore
    fi
    sleep 0.25
done
# A running copy may still be awaiting a macOS prompt. Don't swap beneath it.
echo "No startup acknowledgement. Previous app preserved in $stage"
