const fs = require('fs');
const path = require('path');
const { execSync } = require('child_process');

describe('Project Structure & Code Quality', () => {
  const rootDir = path.join(__dirname, '..');
  const srcDir = path.join(rootDir, 'src');

  test('should have a src directory', () => {
    expect(fs.existsSync(srcDir)).toBe(true);
  });

  test('should have layered architecture directories', () => {
    const dirs = ['controllers', 'services', 'routes', 'dao']; // or models
    dirs.forEach((d) => {
      if (d !== 'dao') {
        expect(fs.existsSync(path.join(srcDir, d))).toBe(true);
      }
    });
    // Allow either 'dao' or 'models'
    const hasDaoOrModels =
      fs.existsSync(path.join(srcDir, 'dao')) || fs.existsSync(path.join(srcDir, 'models'));

    expect(fs.existsSync(path.join(srcDir, 'controllers'))).toBe(true);
    expect(fs.existsSync(path.join(srcDir, 'services'))).toBe(true);
    expect(fs.existsSync(path.join(srcDir, 'routes'))).toBe(true);
    expect(hasDaoOrModels).toBe(true);
  });

  test('server.js should be minimal (entry point only)', () => {
    const serverContent = fs.readFileSync(path.join(rootDir, 'server.js'), 'utf8');
    // Should not contain direct SQL queries
    expect(serverContent).not.toMatch(/SELECT \* FROM/);
    expect(serverContent).not.toMatch(/INSERT INTO/);
    // Should import routes
    expect(serverContent).toMatch(/require\(['"]\.\/src\/routes\/.*['"]\)/);
    // Should not contain inline route handlers (heuristic)
    expect(serverContent).not.toMatch(/app\.(get|post|put|delete)\s*\(\s*['"][^'"]+['"]\s*,\s*\(req/);
  });

  test('should have JSDoc comments', () => {
    const files = [];
    const scan = (dir) => {
      fs.readdirSync(dir).forEach((f) => {
        const fullPath = path.join(dir, f);
        if (fs.statSync(fullPath).isDirectory()) {
          scan(fullPath);
        } else if (f.endsWith('.js')) {
          files.push(fullPath);
        }
      });
    };
    scan(srcDir);

    let jsDocCount = 0;
    files.forEach((file) => {
      const content = fs.readFileSync(file, 'utf8');
      if (content.includes('/**') || content.includes('@param') || content.includes('@returns')) {
        jsDocCount++;
      }
    });

    // At least 50% of files should have some JSDoc
    expect(jsDocCount).toBeGreaterThanOrEqual(files.length * 0.5);
  });

  test('Linting should pass', () => {
    const packageJson = JSON.parse(fs.readFileSync(path.join(rootDir, 'package.json'), 'utf8'));
    expect(packageJson.scripts.lint).toContain('eslint');
    try {
      // Use npx to avoid relying on user-defined scripts for the actual check
      execSync('npx eslint .', { cwd: rootDir, stdio: 'ignore' });
    } catch (e) {
      throw new Error('Linting failed. Run "npm run lint" to see errors.');
    }
  });

  test('Formatting should pass', () => {
    const packageJson = JSON.parse(fs.readFileSync(path.join(rootDir, 'package.json'), 'utf8'));
    expect(packageJson.scripts['format:check']).toContain('prettier');
    try {
      // Use npx to avoid relying on user-defined scripts for the actual check
      execSync('npx prettier --check .', { cwd: rootDir, stdio: 'ignore' });
    } catch (e) {
      throw new Error('Formatting failed. Run "npm run format:check" to see errors.');
    }
  });

  test('should have proper layering (imports)', () => {
    const checkImports = (dir, pattern) => {
      const fullDir = path.join(srcDir, dir);
      if (!fs.existsSync(fullDir)) return; // Directory existence checked elsewhere

      fs.readdirSync(fullDir).forEach((f) => {
        if (!f.endsWith('.js')) return;
        const content = fs.readFileSync(path.join(fullDir, f), 'utf8');
        if (!pattern.test(content)) {
          throw new Error(`File ${dir}/${f} does not import from the correct layer. Expected pattern: ${pattern}`);
        }
      });
    };

    // Routes should import controllers
    checkImports('routes', /require\(['"]\.\.\/controllers\/.*['"]\)/);

    // Controllers should import services
    checkImports('controllers', /require\(['"]\.\.\/services\/.*['"]\)/);

    // Services should import dao
    checkImports('services', /require\(['"]\.\.\/dao\/.*['"]\)/);
  });
});
