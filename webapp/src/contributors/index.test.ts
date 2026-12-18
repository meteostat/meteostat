import { describe, expect, it } from 'vitest';
import { mergeContributors } from './index.ts';

describe('mergeContributors', () => {
  it('adds up people across repositories and leaves out bots', () => {
    const merged = mergeContributors([
      [
        { login: 'alice', type: 'User', contributions: 5 },
        { login: 'Copilot', type: 'Bot', contributions: 17 },
        { login: 'dependabot[bot]', type: 'Bot', contributions: 6 }
      ],
      [
        { login: 'Alice', type: 'User', contributions: 2 },
        { login: 'bob', type: 'User', contributions: 7 },
        { login: 'carol', type: 'User', contributions: 7 },
        { type: 'Anonymous', contributions: 3 }
      ]
    ]);
    expect(merged).toEqual([
      { login: 'alice', contributions: 7 },
      { login: 'bob', contributions: 7 },
      { login: 'carol', contributions: 7 }
    ]);
  });
});
