CREATE TABLE tenant_limits (
    tenant_id TEXT PRIMARY KEY,
    enabled INTEGER NOT NULL CHECK (enabled IN (0, 1)),
    max_width INTEGER NOT NULL,
    max_height INTEGER NOT NULL,
    max_pixels INTEGER NOT NULL,
    memory_mib INTEGER NOT NULL,
    map_mib INTEGER NOT NULL,
    disk_mib INTEGER NOT NULL,
    threads INTEGER NOT NULL,
    timeout_seconds INTEGER NOT NULL
);

CREATE TABLE policy_ceilings (
    id INTEGER PRIMARY KEY CHECK (id = 1),
    max_width INTEGER NOT NULL,
    max_height INTEGER NOT NULL,
    max_pixels INTEGER NOT NULL,
    memory_mib INTEGER NOT NULL,
    map_mib INTEGER NOT NULL,
    disk_mib INTEGER NOT NULL,
    threads INTEGER NOT NULL,
    timeout_seconds INTEGER NOT NULL
);

INSERT INTO policy_ceilings VALUES
    (1, 8192, 8192, 67108864, 512, 1024, 4096, 8, 90);

INSERT INTO tenant_limits VALUES
    ('museum', 1, 4096, 3072, 12582912, 256, 512, 1536, 4, 45),
    ('catalog', 1, 3200, 3200, 10000000, 384, 768, 2048, 6, 60),
    ('legacy-disabled', 0, 640, 480, 307200, 16, 32, 64, 1, 5);
