import { Page } from '@playwright/test';

export async function navigateTo(page: Page, path: string = '/') {
  await page.goto(`http://localhost:8080${path}`);
  await page.waitForLoadState('networkidle');
}

export async function selectLungRegion(page: Page, region: string) {
  // region format: "right-lower", "left-upper", etc.
  await page.click(`[data-testid="region-${region}"]`);
  await page.waitForTimeout(300);
}

export async function selectPattern(page: Page, pattern: string) {
  // pattern format: "honeycombing", "ground-glass", etc.
  await page.click(`[data-testid="pattern-${pattern}"]`);
  await page.waitForTimeout(300);
}

export async function selectDistribution(page: Page, distribution: string) {
  // distribution format: "subpleural", "central", etc.
  await page.click(`[data-testid="distribution-${distribution}"]`);
  await page.waitForTimeout(300);
}

export async function answerQuestion(page: Page, answer: 'yes' | 'no') {
  await page.click(`[data-testid="answer-${answer}"]`);
  await page.waitForTimeout(300);
}

export async function addAnotherFinding(page: Page) {
  await page.click('[data-testid="add-another-finding"]');
  await page.waitForTimeout(300);
}

export async function markFindingComplete(page: Page) {
  await page.click('[data-testid="mark-finding-complete"]');
  await page.waitForTimeout(300);
}

export async function generateReport(page: Page) {
  await page.click('[data-testid="generate-report"]');
  await page.waitForTimeout(500);
}

export async function getActiveFindingId(page: Page): Promise<string | null> {
  const text = await page.textContent('[data-testid="active-finding-id"]');
  return text ? text.trim() : null;
}

export async function getStructuredFindingsCount(page: Page): Promise<number> {
  const text = await page.textContent('[data-testid="structured-findings-count"]');
  return text ? parseInt(text.trim(), 10) : 0;
}

export async function getCurrentQuestion(page: Page): Promise<string> {
  const text = await page.textContent('[data-testid="current-question"]');
  return text ? text.trim() : '';
}

export async function getReportImpression(page: Page): Promise<string> {
  const text = await page.textContent('[data-testid="report-impression"]');
  return text ? text.trim() : '';
}

export async function waitForNextQuestion(page: Page, timeout: number = 2000) {
  await page.waitForSelector('[data-testid="answer-yes"], [data-testid="answer-no"], [data-testid="generate-report"]', { timeout });
}

export async function checkConsoleErrors(page: Page): Promise<string[]> {
  const errors: string[] = [];
  page.on('console', (msg) => {
    if (msg.type() === 'error') {
      errors.push(msg.text());
    }
  });
  return errors;
}

export async function checkNetworkErrors(page: Page): Promise<number[]> {
  const errorStatuses: number[] = [];
  page.on('response', (response) => {
    if (response.status() >= 400) {
      errorStatuses.push(response.status());
    }
  });
  return errorStatuses;
}
