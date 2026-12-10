#!/usr/bin/env python3
"""Exercise the exact prepared cache policy with macOS Foundation (no device or simulator)."""
import pathlib
import subprocess
import tempfile

ROOT = pathlib.Path(__file__).resolve().parents[3]

def main():
    source = (ROOT / 'build/platform/translation/Metal/Devices.m').read_text()
    chunk = source[source.index('static unsigned long long WKShaderPressureFootprint'):source.index('static NSData *translatedLibraryData')]
    header = '''#import <Foundation/Foundation.h>
#import <mach/mach.h>
@protocol MTLDevice <NSObject> @end
#define UIApplicationDidReceiveMemoryWarningNotification @"TestMemoryPressure"
#define AKLog(...) ((void)[NSString stringWithFormat:__VA_ARGS__])
'''
    test = '''
#define CHECK(ok) do { if (!(ok)) { NSLog(@"failed at line %d", __LINE__); return 1; } } while(0)
int main(void) { @autoreleasepool {
    NSObject *d1 = [NSObject new], *d2 = [NSObject new];
    NSCache *a = libraryCache((id)d1), *b = libraryCache((id)d2);
    NSObject *live = [NSObject new];
    [a setObject:live forKey:@"shader"]; [b setObject:live forKey:@"shader"];
    CHECK(a != b && a.countLimit == 1024 && a.totalCostLimit == 64*1024*1024);
    [[NSNotificationCenter defaultCenter] postNotificationName:UIApplicationDidReceiveMemoryWarningNotification object:nil];
    CHECK(![a objectForKey:@"shader"] && ![b objectForKey:@"shader"]);
    CHECK(a.countLimit == 64 && b.totalCostLimit == 8*1024*1024);
    CHECK([live isKindOfClass:NSObject.class]);
    [a setObject:live forKey:@"post-warning"];
    [[NSNotificationCenter defaultCenter] postNotificationName:UIApplicationDidReceiveMemoryWarningNotification object:nil];
    CHECK([a objectForKey:@"post-warning"] == live);
    NSObject *d3 = [NSObject new]; NSCache *c = libraryCache((id)d3);
    CHECK(c.countLimit == 64 && c.totalCostLimit == 8*1024*1024);
} return 0; }
'''
    with tempfile.TemporaryDirectory() as d:
        path = pathlib.Path(d)
        (path/'probe.m').write_text(header+chunk+test)
        subprocess.run(['xcrun','--sdk','macosx','clang','-fobjc-arc','-fblocks','-framework','Foundation',str(path/'probe.m'),'-o',str(path/'probe')],check=True)
        subprocess.run([str(path/'probe')],check=True)
    print('PASS: default / first warning / repeated warning / later device cache')

if __name__ == '__main__':
    main()
