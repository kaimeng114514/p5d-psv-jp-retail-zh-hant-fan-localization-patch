/* cpk_extract.c: fast P5D CPK reader/extractor (CRILAYLA), for the JP->CN patch work.
 *
 *   cpk_extract list <cpk> [substr]
 *   cpk_extract extract <cpk> <outdir> <pathlist.txt>   (one path per line, case-insensitive contains match)
 */
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include <stdint.h>
#include <ctype.h>
#include <direct.h>

#define TOC_OFF 0x810
#define CONTENT 0x800

static uint32_t be32(const unsigned char *p) { return ((uint32_t)p[0] << 24) | ((uint32_t)p[1] << 16) | ((uint32_t)p[2] << 8) | p[3]; }
static uint64_t be64(const unsigned char *p) { return ((uint64_t)be32(p) << 32) | be32(p + 4); }

typedef struct { FILE *f; long rows_off, str_off; int nrows, rowlen; } CPK;

static int cpk_open(CPK *c, const char *path)
{
    unsigned char hdr[64];
    c->f = fopen(path, "rb");
    if (!c->f) { perror(path); return -1; }
    fseek(c->f, TOC_OFF, SEEK_SET);
    if (fread(hdr, 1, 4, c->f) != 4 || memcmp(hdr, "@UTF", 4)) { fprintf(stderr, "%s: no @UTF\n", path); return -1; }
    if (fread(hdr, 1, 28, c->f) != 28) return -1;
    uint32_t size = be32(hdr), rows_rel = be32(hdr + 4), str_rel = be32(hdr + 8);
    /* be32(hdr+12) data_rel, be32(hdr+16) tname, be16 ncols (hdr+20), be16 rowlen (hdr+22), be32 nrows (hdr+24) */
    int rowlen = ((int)hdr[22] << 8) | hdr[23];
    int nrows = (int)be32(hdr + 24);
    long hbase = TOC_OFF + 8;
    c->rows_off = hbase + (long)rows_rel;
    c->str_off = hbase + (long)str_rel;
    c->nrows = nrows;
    c->rowlen = rowlen;
    (void)size;
    return 0;
}

static void cpk_str(CPK *c, uint32_t off, char *out, int cap)
{
    int n = 0;
    fseek(c->f, c->str_off + (long)off, SEEK_SET);
    for (;;) {
        int ch = fgetc(c->f);
        if (ch == EOF || ch == 0) break;
        if (n < cap - 1) out[n++] = (char)ch;
    }
    out[n] = 0;
}

typedef struct { char path[512]; uint32_t fsize, esize; uint64_t foff; } Ent;

static int cpk_entry(CPK *c, int r, Ent *e)
{
    unsigned char row[64];
    fseek(c->f, c->rows_off + (long)r * c->rowlen, SEEK_SET);
    if (fread(row, 1, c->rowlen, c->f) != (size_t)c->rowlen) return -1;
    uint32_t d_off = be32(row), n_off = be32(row + 4);
    e->fsize = be32(row + 8);
    e->esize = be32(row + 12);
    e->foff = CONTENT + be64(row + 16);
    char d[256], n[256];
    cpk_str(c, d_off, d, sizeof d);
    cpk_str(c, n_off, n, sizeof n);
    if (!d[0] || d[strlen(d) - 1] == '/') snprintf(e->path, sizeof e->path, "%s%s", d, n);
    else snprintf(e->path, sizeof e->path, "%s/%s", d, n);
    return 0;
}

/* ---- CRILAYLA (CriPakTools' algorithm) ---- */
static int next_bits(const unsigned char *in, long *off, unsigned char *pool, int *left, int count)
{
    int out = 0, produced = 0;
    while (produced < count) {
        if (*left == 0) { *pool = in[*off]; *left = 8; (*off)--; }
        int take = (*left > (count - produced)) ? (count - produced) : *left;
        out <<= take;
        out |= ((*pool) >> (*left - take)) & ((1 << take) - 1);
        *left -= take;
        produced += take;
    }
    return out;
}

static unsigned char *crilayla(const unsigned char *in, long inlen, long *outlen)
{
    if (inlen < 0x10 || memcmp(in, "CRILAYLA", 8)) return NULL;
    int32_t usize, hdr_off;
    memcpy(&usize, in + 8, 4);
    memcpy(&hdr_off, in + 12, 4);
    if (usize <= 0 || hdr_off < 0) return NULL;
    long osize = (long)usize + 0x100;
    unsigned char *out = malloc(osize);
    if (!out) return NULL;
    memset(out, 0, osize);
    memcpy(out, in + hdr_off + 0x10, 0x100);
    long input_offset = inlen - 0x100 - 1;
    unsigned char pool = 0; int left = 0;
    long output_end = 0x100 + (long)usize - 1;
    long bytes_output = 0;
    static const int vle[4] = {2, 3, 5, 8};
    while (bytes_output < usize) {
        if (next_bits(in, &input_offset, &pool, &left, 1) > 0) {
            long backref = (output_end - bytes_output) + next_bits(in, &input_offset, &pool, &left, 13) + 3;
            long length = 3;
            int lvl;
            for (lvl = 0; lvl < 4; lvl++) {
                int v = next_bits(in, &input_offset, &pool, &left, vle[lvl]);
                length += v;
                if (v != (1 << vle[lvl]) - 1) break;
            }
            if (lvl == 4) { int v; do { v = next_bits(in, &input_offset, &pool, &left, 8); length += v; } while (v == 255); }
            for (long i = 0; i < length; i++) out[output_end - bytes_output++] = out[backref--];
        } else {
            out[output_end - bytes_output++] = (unsigned char)next_bits(in, &input_offset, &pool, &left, 8);
        }
    }
    *outlen = osize;
    return out;
}

static unsigned char *read_entry(CPK *c, Ent *e, long *len, int *decompressed)
{
    unsigned char *buf = malloc(e->fsize ? e->fsize : 1);
    if (!buf) return NULL;
    fseek(c->f, (long)e->foff, SEEK_SET);
    if (fread(buf, 1, e->fsize, c->f) != e->fsize) { free(buf); return NULL; }
    *len = e->fsize;
    *decompressed = 0;
    if (e->fsize != e->esize) {
        long dl = 0;
        unsigned char *d = crilayla(buf, (long)e->fsize, &dl);
        if (d) { free(buf); buf = d; *len = dl; *decompressed = 1; }
    }
    return buf;
}

static void mkdirs(const char *path)
{
    char tmp[1024];
    snprintf(tmp, sizeof tmp, "%s", path);
    for (char *p = tmp + 1; *p; p++) {
        if (*p == '/') { *p = 0; _mkdir(tmp); *p = '/'; }
    }
}

static int ci_contains(const char *hay, const char *needle)
{
    size_t nl = strlen(needle);
    for (const char *p = hay; *p; p++) if (_strnicmp(p, needle, nl) == 0) return 1;
    return 0;
}

int main(int argc, char **argv)
{
    if (argc < 3) { fprintf(stderr, "usage: %s list <cpk> [substr] | extract <cpk> <outdir> <listfile>\n", argv[0]); return 2; }
    CPK c;
    if (cpk_open(&c, argv[2])) return 1;
    if (!strcmp(argv[1], "list")) {
        const char *sub = argc > 3 ? argv[3] : "";
        for (int r = 0; r < c.nrows; r++) {
            Ent e;
            if (cpk_entry(&c, r, &e)) break;
            if (!e.path[0]) continue;
            if (*sub && !ci_contains(e.path, sub)) continue;
            printf("%c %10u %10u %s\n", e.fsize != e.esize ? 'C' : ' ', e.fsize, e.esize, e.path);
        }
        return 0;
    }
    if (!strcmp(argv[1], "extract")) {
        const char *outdir = argv[3], *listfile = argv[4];
        FILE *lf = fopen(listfile, "r");
        if (!lf) { perror(listfile); return 1; }
        char line[512];
        int n = 0;
        while (fgets(line, sizeof line, lf)) {
            size_t l = strlen(line);
            while (l && (line[l - 1] == '\n' || line[l - 1] == '\r')) line[--l] = 0;
            if (l >= 3 && (unsigned char)line[0] == 0xEF && (unsigned char)line[1] == 0xBB && (unsigned char)line[2] == 0xBF) { memmove(line, line + 3, l - 2); l -= 3; }
            if (!l) continue;
            int found = 0;
            for (int r = 0; r < c.nrows; r++) {
                Ent e;
                if (cpk_entry(&c, r, &e)) break;
                if (!e.path[0]) continue;
                if (_stricmp(e.path, line) != 0) continue;
                long len = 0; int dec = 0;
                unsigned char *data = read_entry(&c, &e, &len, &dec);
                if (!data) { fprintf(stderr, "read fail %s\n", e.path); continue; }
                char dst[1024];
                snprintf(dst, sizeof dst, "%s/%s", outdir, e.path);
                mkdirs(dst);
                FILE *o = fopen(dst, "wb");
                if (o) { fwrite(data, 1, len, o); fclose(o); }
                free(data);
                found = 1;
                n++;
                if (found) break;
            }
            if (!found) fprintf(stderr, "not found: %s\n", line);
        }
        fclose(lf);
        fprintf(stderr, "extracted %d files\n", n);
        return 0;
    }
    return 2;
}
