export function renderPolicy(limits) {
  return `<?xml version="1.0" encoding="UTF-8"?>
<policymap>
  <policy domain="resource" name="width" value="${limits.max_width}P"/>
  <policy domain="resource" name="height" value="${limits.max_height}P"/>
  <policy domain="resource" name="memory" value="${limits.memory_mib}MiB"/>
  <policy domain="coder" rights="none" pattern="PDF"/>
</policymap>
`;
}
