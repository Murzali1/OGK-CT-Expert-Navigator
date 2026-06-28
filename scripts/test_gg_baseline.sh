#!/bin/bash

echo "=== GROUND GLASS BASELINE TEST ==="
echo "Testing SPRINT15B_STABLE baseline for Ground Glass workflow..."

cd /Users/dr.murzalin/Projects/OGK-CT-Expert-Navigator

# Run Playwright test with visible browser
echo "Running Ground Glass workflow test..."
npx playwright test tests/e2e/ground_glass_baseline.spec.ts --headed --no-exit 2>&1 | tee /tmp/gg_test.log

# Check exit code
if [ $? -eq 0 ]; then
  echo ""
  echo "✅ BASELINE TEST PASSED"
  exit 0
else
  echo ""
  echo "❌ BASELINE TEST FAILED"
  tail -50 /tmp/gg_test.log
  exit 1
fi
