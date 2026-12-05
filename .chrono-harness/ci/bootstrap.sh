#!/bin/sh
set -eu

# The native workflow runs this script before any mise tools are on PATH.
stage=$(mktemp -d "${RUNNER_TEMP:?missing Actions temporary directory}/chrono-mise.XXXXXXXX")
case "$(uname -s)-$(uname -m)" in
    Linux-x86_64) asset=linux-x64; digest=9c12c24f5eac6b6357e5265e2629166cc3005459037f5d747680a99e375ff2ab ;;
    Darwin-arm64) asset=macos-arm64; digest=87b2bd5a1b88a612ee8856df23499404b115870b5a8a8e008763c7cd51c8d412 ;;
    *) echo "Unsupported hosted platform" >&2; exit 1 ;;
esac
curl --fail --silent --show-error --location "https://github.com/jdx/mise/releases/download/v2026.11.12/mise-v2026.11.12-$asset" --output "$stage/mise"
(cd "$stage" && printf '%s  mise\n' "$digest" | shasum -a 256 -c -)
chmod 700 "$stage/mise"
export PATH="$stage:$PATH"
mise trust
# Replay the host's resolved, checksum-verified Version selection for this acceptance run.
selection=.chrono-harness/state/tool-selection/versions.toml
mkdir -p .chrono-harness/state/tool-selection .chrono-harness/bin
cat > "$selection" <<'VERSIONS'
chrono-cache = ["0.1.11", "sha256:02ec8f4d0eeb304d66caa7edb7b73c3ca3a518a9c808a954f33c81be0d33951a", "sha256:051dc2d99c0517761dc4278420881baac72e823f2fe98133379e01f5c6873e7c"]
chrono-ci = ["0.1.19", "sha256:9449a26f426afa1e6e28d8ccb22dce255978294a02fa9621dfc7502c67047bd0", "sha256:26721a8e2f0de2244fa9830cabbd88c496faa4c3673d7b8d780a7bcda9c02942"]
chrono-diagnostics = ["0.1.8", "sha256:6cc54c1d1f0db1b979d17aaa4d0244f882cbe29683fd5c30f3eb52f1d9d65a9a", "sha256:a1243328e5ace46f71b2862919effea025df68bae395a82edcb6cd1332ccd2bb"]
chrono-distribution = ["0.1.10", "sha256:3d8fdfadd0a70b4b148f67666a0ea0294a57383a83303adfc2f14d523f91e89b", "sha256:0be7eb2da3676d554cee2c424c687a7d2716454f18a93bbe4ca521f910518b79"]
chrono-harness = ["0.1.37", "sha256:40652d4bc08c963f2813fb72b12264d67aba7a6fcc935e2704c92d06e6622d7a", "sha256:5af5a027385695ef4ec1f3265d11bab444aa8996dcf69e6d87c5a913d1b4621e"]
chrono-host-bootstrap = ["0.1.14", "sha256:30476240053b372f5c35fdc780b0ee589430ed3a81f2df4a429734b75c0746f3", "sha256:3abc37737e0c3245281666f306367c47e24a62dd7a450311ab505589a4ddd6a9"]
chrono-host-release = ["0.1.15", "sha256:13cc8a4f0992f04c5f02da11933b433ad2772895cd161efc90b90be583bb32ac", "sha256:705cf0996404485bd53c6d9622f0903a010c3e555c58852b1949c48d5a43b21a"]
chrono-inputs = ["0.1.14", "sha256:66107e5d1385e79fa4680358d9a01320779d8ce357c12b1ad0f73bebe8930e07", "sha256:889c4514f0fa64aae0514d9ffeefcdb24f3a04e9fa04f3b96bdc339e143fa9fa"]
chrono-instructions = ["0.1.15", "sha256:10d145f730b7f1aba44142eed6dcdd6c54e762075ed0b00254c624e5847244ee", "sha256:707e389a3b527a674ea88799969873adf9549127d4e95749c34ae073dc879f4a"]
chrono-judge-ci = ["0.1.19", "sha256:922c0039ac68e1bd0497d723c6f03aa616d4b3af3c37010d3dae03839f173c53", "sha256:947fc2c06be2c948b6629e5f555e025013d7abe0dc6992632c17fec3f5300b0e"]
chrono-judge-cost = ["0.1.8", "sha256:340e7693cd67673e3574f76471a891c0630418bd6faa9b1d0f22301ade504be4", "sha256:d3d32451b1241b1fdc2f8ff22f79988f3920e7de0f3918acdf7d0e0770912309"]
chrono-judge-filemap = ["0.1.18", "sha256:67bf8e52efd786dec5cb58631a4fd7bc4a9836146ba605ab2dec7ab6eef4094f", "sha256:7cadda0278d6feab893718316995d836d6cd716c3c8346fbd95eb79e914b0e12"]
chrono-judge-mixed = ["0.1.11", "sha256:024f2a9256f9254da94972457d8004bb0fe140eb5276e1eaf8b3323ab872795f", "sha256:e633be8b6aa15f7750ddaa99d12499617cb887729a6012cfb61fe2c44cb986e9"]
chrono-judge-projects = ["0.1.22", "sha256:00ca965dded90b4ac32b9c9f916929d148c1265adec2151292d4be72ed968854", "sha256:0e3bdf92071dd09ab45f3989745a2f729afdbae117e5ebc097a255c65cd98acd"]
chrono-judge-registration = ["0.1.31", "sha256:34e214b02ca3446309eeea74d9600b12b9a535286ef7742148a144274e56f99f", "sha256:ab27ccf36596f775be8498282a39a4bb70de75f09f332304271948428bb27d34"]
chrono-judge-routes = ["0.1.14", "sha256:f3eca226e436bcff3ae2db6ae71f8fa118c982f86ba6389488ce48713d43fd3a", "sha256:65a42fbef293ca1b600a5a07e036826bb465efa72b6d051ce33a3bda8d498be6"]
chrono-judge-workflow = ["0.1.14", "sha256:3b1a6c07c64ea01c7ef184d03e24b1d25916a3546d12043bb87d644687840f43", "sha256:7df0cf8e9841eb3f2ffb03d73969b76e41e7159f673c4edec5b12e2ba3ddd2bb"]
chrono-pr = ["0.1.29", "sha256:8e5bc5a51764428744a567dd9579ef6033b970df125ea67db8733e1ceb44f4a0", "sha256:5effc4a794370ba319074084f12869dc760ac27defe2157dceb10f4e14d200b6"]
chrono-test-git = ["0.1.7", "sha256:b5fd69432c7769af0066a06f9a20a84c047840d76481ac94fa30097fce63876d", "sha256:f984c1059813ab9bc36e03b5b25fe60c6f918aab25f4c0a59fdcdfe19952dcb4"]
chrono-test-git-profile = ["0.1.7", "sha256:f7a96b96af167b8af5accb338205971f4677f5667a8a8af38a06ced920abc02b", "sha256:613a76d5c08ca70b1ad3f28bcf033173664fd6dfd78e7f9de3ce789c0ec2e3db"]
chrono-worktree = ["0.1.25", "sha256:0f04a8c043a481bdea991676fe9d3ea6fba281169f0924432c3b0261d9141b72", "sha256:c1ffaf9b8dc45a594209bc5920a4d06b39728a9a0bbb919c4b6763e456bdc0ac"]
VERSIONS
for tool in $(cut -d ' ' -f 1 "$selection"); do
    mise install "http:$tool"
done
for program in $(jq -r '.tools[].program | select(startswith(".chrono-harness/bin/"))' .chrono-harness/config.json); do
    ln -sf "$(mise which "${program##*/}")" "$program"
done
mise run spec-release-native-check --install-only
printf '%s\n' "$stage" >> "$GITHUB_PATH"
mise bin-paths >> "$GITHUB_PATH"
