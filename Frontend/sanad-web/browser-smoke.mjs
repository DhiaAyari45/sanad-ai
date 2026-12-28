import { chromium, expect } from '@playwright/test';
import { mkdir } from 'node:fs/promises';
import { resolve } from 'node:path';

const browser = await chromium.launch({
  executablePath: 'C:\\Program Files\\Google\\Chrome\\Application\\chrome.exe',
  headless: true,
});
const page = await browser.newPage({ viewport: { width: 1440, height: 900 } });
const errors = [];
page.on('pageerror', error => errors.push(error.message));

try {
  await page.goto('http://localhost:4200/', { waitUntil: 'networkidle' });
  await page.getByRole('heading', { name: 'Un espace commun pour agir vite' }).waitFor();
  await page.getByRole('button', { name: 'Connexion', exact: true }).click();
  await page.locator('#username').fill('sanad-e2e-practitioner');
  await page.locator('#password').fill(process.env.SANAD_E2E_PASSWORD || 'sanad-test-only-123');
  await page.locator('#kc-login').click();
  await page.waitForURL('http://localhost:4200/**');
  await page.getByText('sanad-e2e-practitioner', { exact: true }).waitFor();

  await page.locator('nav').getByRole('link', { name: 'Consultations' }).click();
  await page.getByRole('heading', { name: 'Consultations', exact: true }).waitFor();
  await page.getByRole('heading', { name: 'Proposer un créneau' }).waitFor();
  await page.getByRole('button', { name: 'Ouvrir la consultation' }).first().click();
  await page.getByRole('button', { name: "Voir l'historique autorisé" }).waitFor();

  await page.locator('nav').getByRole('link', { name: 'Accréditation' }).click();
  await page.getByRole('heading', { name: 'Accréditation', exact: true }).waitFor();
  await page.getByRole('heading', { name: 'Mes dossiers' }).waitFor();
  await page.locator('.dossier-list button').first().click();
  await expect(page.getByRole('heading', { name: 'Justificatifs' })).toBeVisible();

  const screenshot = resolve('../../output/runtime/browser-smoke.png');
  await mkdir(resolve('../../output/runtime'), { recursive: true });
  await page.screenshot({ path: screenshot, fullPage: true });
  await page.setViewportSize({ width: 390, height: 844 });
  await page.locator('nav').getByRole('link', { name: 'Consultations' }).click();
  await page.getByRole('heading', { name: 'Consultations', exact: true }).waitFor();
  const mobileScreenshot = resolve('../../output/runtime/browser-smoke-mobile.png');
  await page.screenshot({ path: mobileScreenshot, fullPage: true });
  const pageWidth = await page.evaluate(() => document.documentElement.scrollWidth);
  if (pageWidth > 391) throw new Error(`Débordement horizontal sur mobile : ${pageWidth}px`);

  for (const [username, section, heading] of [
    ['sanad-e2e-admin', 'Accréditation', 'Dossiers reçus'],
    ['sanad-e2e-organisation', 'Ressources', 'Médicaments et campagnes'],
    ['sanad-e2e-coordinator', 'Urgences', 'Créer une alerte'],
    ['sanad-e2e-ui-patient', 'Dossiers médicaux', 'Dossiers médicaux'],
  ]) {
    const rolePage = await browser.newPage();
    rolePage.on('pageerror', error => errors.push(`${username}: ${error.message}`));
    await rolePage.goto('http://localhost:4200/', { waitUntil: 'networkidle' });
    await rolePage.getByRole('button', { name: 'Connexion', exact: true }).click();
    await rolePage.locator('#username').fill(username);
    await rolePage.locator('#password').fill(process.env.SANAD_E2E_PASSWORD || 'sanad-test-only-123');
    await rolePage.locator('#kc-login').click();
    await rolePage.waitForURL('http://localhost:4200/**');
    await rolePage.locator('nav').getByRole('link', { name: section }).click();
    await rolePage.getByRole('heading', { name: heading }).waitFor();
    await rolePage.close();
  }
  if (errors.length) throw new Error(`Erreurs JavaScript : ${errors.join('; ')}`);
  console.log(`Browser smoke passed. Screenshots: ${screenshot}, ${mobileScreenshot}`);
} finally {
  await browser.close();
}
