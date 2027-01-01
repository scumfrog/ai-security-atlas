import { describe, expect, it } from 'vitest';
import { sourceLabel } from './urls';

describe('sourceLabel', () => {
  it('names the site and the last part of the path', () => {
    expect(sourceLabel('https://atlas.mitre.org/techniques/AML.T0110')).toBe(
      'atlas.mitre.org: AML.T0110',
    );
    expect(sourceLabel('https://www.example.org/a/b/')).toBe('example.org: b');
  });

  it('names only the site when there is no path', () => {
    expect(sourceLabel('https://a2a-protocol.org/')).toBe('a2a-protocol.org');
  });
});
