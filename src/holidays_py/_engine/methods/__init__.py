"""Every method a definition can reference, registered on import.

builtins holds the well-known methods from holidays/definitions METHODS.yml.
hebrew holds the Jewish holidays, which several regions share. The other
modules hold the custom methods of one country each, ported from the Ruby
source in that country's YAML methods: block.
"""

from holidays_py._engine.methods import (  # noqa: F401  (each import registers its methods)
    ar,
    au,
    builtins,
    ca,
    ch,
    cl,
    cn,
    co,
    de,
    fi,
    hebrew,
    ie,
    is_,
    jp,
    kr,
    lv,
    ma,
    my,
    nz,
    ph,
    se,
    tr,
    us,
)
