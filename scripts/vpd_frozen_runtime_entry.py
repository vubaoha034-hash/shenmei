"""Run a native VPD entry with separately restored, version-checked dependencies.

Only dependency paths are adapted. Native version probes, source hashes, pixel
comparisons, historical event/cwd checks, actor checks and rollback stay active.
This does not install packages, change CODEX_THREAD_ID, or modify global caches.
"""
import argparse
from pathlib import Path
import runpy
import sys


def configure(checkout, runtime):
    pillow_site = (runtime / 'pillow-site').resolve(strict=True)
    sys.path[:0] = [str(checkout), str(pillow_site)]
    import PIL
    from visual_memory import vpd_registered_type_composite as composite
    if (PIL.__version__ != composite.VERSIONS['pillow']
            or not Path(PIL.__file__).resolve().is_relative_to(pillow_site)):
        raise RuntimeError('FROZEN_PILLOW_NOT_LOADED')
    native_renderer = composite.renderer
    composite.RUNTIME = runtime

    def use_frozen_runtime(root):
        render = native_renderer(root)
        render.__globals__['RUNTIME'] = runtime
        return render

    # Probe native versions and exact archived helper before any state mutation.
    use_frozen_runtime(checkout)
    composite.renderer = use_frozen_runtime


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--runtime-root', required=True, type=Path)
    parser.add_argument('--mode', choices=['verify', 'writer'], default='verify')
    parser.add_argument('native_args', nargs=argparse.REMAINDER)
    args = parser.parse_args()
    checkout = Path(__file__).resolve().parents[1]
    runtime = args.runtime_root.resolve(strict=True)
    configure(checkout, runtime)
    if args.mode == 'verify':
        if args.native_args:
            parser.error('verify takes no native writer arguments')
        entry = checkout / 'scripts/verify_visual_memory.py'
        forwarded = ['--vpd-state', '--status-card']
    else:
        entry = checkout / 'scripts/vpd_codex_takeover.py'
        forwarded = args.native_args
        if forwarded[:1] == ['--']:
            forwarded = forwarded[1:]
        if not forwarded:
            parser.error('writer requires explicit native arguments')
    sys.argv = [str(entry), *forwarded]
    runpy.run_path(str(entry), run_name='__main__')


if __name__ == '__main__':
    main()
