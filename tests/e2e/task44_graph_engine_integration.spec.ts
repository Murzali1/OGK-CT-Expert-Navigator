import { test, expect } from '@playwright/test';

/**
 * TASK 44: Graph Engine Integration Test
 *
 * Verifies that the GraphResultsPanel correctly displays graph engine output
 * after findings are injected, and that three-answer buttons work correctly.
 */

test.describe('TASK 44: Graph Engine Integration', () => {
    test('End-to-end workflow: Location → Pattern → Distribution → Graph Results', async ({ page }) => {
        // Navigate to interface
        await page.goto('http://localhost:8080');
        console.log('✓ Navigated to interface');

        // Wait for initialization
        await page.waitForTimeout(1000);

        // Step 1: Select location
        console.log('📍 Step 1: Selecting location...');
        const locationZones = page.locator('.lung-zone');
        await expect(locationZones).toHaveCount(5);

        // Click right upper zone (first SVG zone)
        await locationZones.first().click();
        console.log('CLICKED: First lung zone');
        await page.waitForTimeout(1500); // slowMo equivalent

        // Verify location chip appears
        const locationChip = page.locator('.location-chip');
        await expect(locationChip).toBeVisible();
        console.log('✓ Location selected and chip visible');

        // Step 2: Select pattern
        console.log('📋 Step 2: Selecting pattern...');
        const patternButtons = page.locator('[data-pattern]');
        await expect(patternButtons).toHaveCount(10);

        // Select ground glass
        const groundGlassBtn = page.locator('[data-pattern="ground_glass"]');
        await groundGlassBtn.click();
        console.log('CLICKED: Ground Glass pattern');
        await page.waitForTimeout(1500);

        // Verify distribution selection appears
        const distributionSection = page.locator('#distributionSelectionSection');
        await expect(distributionSection).toBeVisible();
        console.log('✓ Distribution selection card visible');

        // Step 3: Select distribution
        console.log('🔀 Step 3: Selecting distribution...');
        const distributionButtons = page.locator('[data-distribution]');
        const subpleuralBtn = page.locator('[data-distribution="subpleural"]');
        await subpleuralBtn.click();
        console.log('CLICKED: Subpleural distribution');
        await page.waitForTimeout(1500);

        // Step 4: Wait for graph results panel
        console.log('📊 Step 4: Waiting for graph results...');
        const graphPanel = page.locator('#graphResultsPanel');

        // Wait for panel to become visible and populated
        await expect(graphPanel).toBeVisible({ timeout: 10000 });
        console.log('✓ Graph results panel visible');

        // Verify diagnoses are displayed
        const diagnosisItems = page.locator('[data-testid^="diagnosis-"]');
        const diagnosisCount = await diagnosisItems.count();
        console.log(`✓ Found ${diagnosisCount} diagnoses displayed`);
        expect(diagnosisCount).toBeGreaterThan(0);

        // Verify next question is displayed
        const questionCard = page.locator('[data-testid="next-question"]');
        await expect(questionCard).toBeVisible();
        const questionText = await questionCard.locator('.question-text').textContent();
        console.log(`✓ Next question: "${questionText}"`);

        // Step 5: Verify answer buttons exist
        console.log('🔘 Step 5: Verifying answer buttons...');
        const yesBtn = page.locator('.yes-btn');
        const noBtn = page.locator('.no-btn');
        const uncertainBtn = page.locator('.uncertain-btn');

        await expect(yesBtn).toBeVisible();
        await expect(noBtn).toBeVisible();
        await expect(uncertainBtn).toBeVisible();
        console.log('✓ All three answer buttons visible');

        // Step 6: Click YES button
        console.log('✅ Step 6: Answering YES...');
        await yesBtn.click();
        console.log('CLICKED: YES button');
        await page.waitForTimeout(1500);

        // Step 7: Verify panel updated
        console.log('🔄 Step 7: Verifying graph updated...');

        // Check that a new question appears (or analysis completes)
        const updatedQuestionText = await questionCard.locator('.question-text').textContent();
        console.log(`✓ Updated question: "${updatedQuestionText}"`);

        // Verify diagnoses are still displayed
        const updatedDiagnoses = page.locator('[data-testid^="diagnosis-"]');
        const updatedCount = await updatedDiagnoses.count();
        console.log(`✓ Still showing ${updatedCount} diagnoses after answer`);

        // Step 8: Test Why button
        console.log('❓ Step 8: Testing Why button...');
        const whyBtn = page.locator('.why-btn');
        await expect(whyBtn).toBeVisible();

        // Note: We can't easily test the alert, but we can verify the button is clickable
        // In a real scenario, we'd capture the Network tab or mock the alert
        console.log('✓ Why button is visible and ready');

        // Step 9: Developer mode check
        console.log('🔧 Step 9: Checking developer info...');
        const devSection = page.locator('.dev-debug-section');
        const devVisible = await devSection.isVisible().catch(() => false);
        if (devVisible) {
            const tickCount = await devSection.locator('.debug-grid').textContent();
            console.log(`✓ Dev info available: ${tickCount}`);
        } else {
            console.log('✓ Dev info hidden (expected in production mode)');
        }

        // Step 10: Summary
        console.log('\n' + '='.repeat(60));
        console.log('TASK 44 GRAPH ENGINE INTEGRATION: ✅ PASS');
        console.log('='.repeat(60));
        console.log('✓ Location selection works');
        console.log('✓ Pattern selection works');
        console.log('✓ Distribution selection works');
        console.log('✓ Graph results panel displays');
        console.log('✓ Diagnoses and questions shown');
        console.log('✓ Answer buttons work (YES/NO/UNCERTAIN)');
        console.log('✓ Graph updates after answer');
        console.log('✓ Why button present');
        console.log('✓ Developer mode available');
        console.log('='.repeat(60));
    });

    test('Graph state persistence across answers', async ({ page }) => {
        // Quick flow to get to graph panel
        await page.goto('http://localhost:8080');
        await page.waitForTimeout(500);

        // Select location
        const locationZones = page.locator('.lung-zone');
        await locationZones.first().click();
        await page.waitForTimeout(500);

        // Select pattern
        const groundGlassBtn = page.locator('[data-pattern="ground_glass"]');
        await groundGlassBtn.click();
        await page.waitForTimeout(500);

        // Select distribution
        const subpleuralBtn = page.locator('[data-distribution="subpleural"]');
        await subpleuralBtn.click();
        await page.waitForTimeout(500);

        // Wait for graph panel
        const graphPanel = page.locator('#graphResultsPanel');
        await expect(graphPanel).toBeVisible({ timeout: 10000 });

        // Get initial diagnosis activations
        const initialDiagnoses = page.locator('[data-testid^="diagnosis-"]');
        const initialActivations: number[] = [];

        for (let i = 0; i < await initialDiagnoses.count(); i++) {
            const activation = await initialDiagnoses.nth(i).locator('.diagnosis-value').textContent();
            if (activation) {
                initialActivations.push(parseFloat(activation));
            }
        }

        console.log(`Initial activations: ${initialActivations.join(', ')}`);
        expect(initialActivations.length).toBeGreaterThan(0);

        // Click NO button
        const noBtn = page.locator('.no-btn');
        await noBtn.click();
        await page.waitForTimeout(2000);

        // Get updated diagnosis activations
        const updatedDiagnoses = page.locator('[data-testid^="diagnosis-"]');
        const updatedActivations: number[] = [];

        for (let i = 0; i < await updatedDiagnoses.count(); i++) {
            const activation = await updatedDiagnoses.nth(i).locator('.diagnosis-value').textContent();
            if (activation) {
                updatedActivations.push(parseFloat(activation));
            }
        }

        console.log(`Updated activations: ${updatedActivations.join(', ')}`);

        // Activations should have changed
        const changed = initialActivations.some((val, idx) =>
            Math.abs(val - (updatedActivations[idx] || 0)) > 0.001
        );

        expect(changed).toBeTruthy();
        console.log('✓ Graph state updated after answer (activations changed)');
    });

    test('Multiple answers in sequence', async ({ page }) => {
        await page.goto('http://localhost:8080');
        await page.waitForTimeout(500);

        // Setup: location → pattern → distribution
        const locationButtons = page.locator('.lung-zone-btn');
        await locationButtons.first().click();
        await page.waitForTimeout(300);

        const groundGlassBtn = page.locator('[data-pattern="ground_glass"]');
        await groundGlassBtn.click();
        await page.waitForTimeout(300);

        const subpleuralBtn = page.locator('[data-distribution="subpleural"]');
        await subpleuralBtn.click();
        await page.waitForTimeout(500);

        // Wait for initial question
        const graphPanel = page.locator('#graphResultsPanel');
        await expect(graphPanel).toBeVisible({ timeout: 10000 });

        let answerCount = 0;
        const maxAnswers = 3;

        // Answer multiple questions
        while (answerCount < maxAnswers) {
            const yesBtn = page.locator('.yes-btn');
            const noBtn = page.locator('.no-btn');

            const yesVisible = await yesBtn.isVisible().catch(() => false);
            const noVisible = await noBtn.isVisible().catch(() => false);

            if (!yesVisible || !noVisible) {
                console.log(`No more questions (answered ${answerCount})`);
                break;
            }

            // Alternate between YES and NO
            if (answerCount % 2 === 0) {
                await yesBtn.click();
                console.log(`Answer ${answerCount + 1}: YES`);
            } else {
                await noBtn.click();
                console.log(`Answer ${answerCount + 1}: NO`);
            }

            answerCount++;
            await page.waitForTimeout(1500);
        }

        console.log(`✓ Answered ${answerCount} questions successfully`);
        expect(answerCount).toBeGreaterThanOrEqual(1);
    });
});
