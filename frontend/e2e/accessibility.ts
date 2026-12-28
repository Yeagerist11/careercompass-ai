import type { Page, TestInfo } from '@playwright/test';
import { writeFile } from 'node:fs/promises';

interface Violation {
  id: string;
  impact: string;
  help: string;
  helpUrl: string;
  nodes: { target: string[]; failureSummary: string }[];
}

// The scanner is a separate test tool. Keep raw page markup, inputs and tokens out of reports.
export async function scan(page: Page, testInfo: TestInfo, name: string) {
  const path = process.env.STAGE5_AXE_PATH;
  if (!path) return;
  await page.addScriptTag({ path });
  const report = await page.evaluate(async () => {
    const axe = (
      window as unknown as {
        axe: {
          version: string;
          run: (options: object) => Promise<{ violations: Violation[]; incomplete: Violation[] }>;
        };
      }
    ).axe;
    const result = await axe.run({
      runOnly: { type: 'tag', values: ['wcag2a', 'wcag2aa', 'wcag21a', 'wcag21aa'] },
    });
    return {
      version: axe.version,
      violations: result.violations.map(({ id, impact, help, helpUrl, nodes }) => ({
        id,
        impact,
        help,
        helpUrl,
        nodes: nodes.map(({ target, failureSummary }) => ({ target, failureSummary })),
      })),
      incomplete: result.incomplete.map((item) => item.id),
      contrast: result.incomplete
        .filter((item) => item.id === 'color-contrast')
        .flatMap((item) =>
          item.nodes.map(({ target, failureSummary }) => ({ target, failureSummary })),
        ),
    };
  });
  await writeFile(
    testInfo.outputPath(`axe-${name}.json`),
    JSON.stringify({ name, ...report }, null, 2) + '\n',
  );
}
