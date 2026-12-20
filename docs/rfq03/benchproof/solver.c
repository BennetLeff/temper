// Narrow SuiteSparse CHOLMOD interface. The Rust side supplies the grounded
// lower triangle, with duplicate contributions allowed. No diagonal damping.
#include <cholmod.h>
#include <string.h>

int solve_sheet(int n, int count, const int *row, const int *col,
                const double *val, double *rhs) {
    cholmod_common c;
    if (!cholmod_start(&c)) return 0;
    c.supernodal = CHOLMOD_SIMPLICIAL;
    c.nmethods = 1;
    c.method[0].ordering = CHOLMOD_AMD;
    cholmod_triplet *t = cholmod_allocate_triplet(n, n, count, -1, CHOLMOD_REAL, &c);
    cholmod_sparse *a = NULL;
    cholmod_factor *l = NULL;
    cholmod_dense *b = NULL, *x = NULL;
    int ok = 0;
    if (!t) goto done;
    memcpy(t->i, row, count * sizeof(int));
    memcpy(t->j, col, count * sizeof(int));
    memcpy(t->x, val, count * sizeof(double));
    t->nnz = count;
    a = cholmod_triplet_to_sparse(t, count, &c);
    cholmod_free_triplet(&t, &c);
    if (!a) goto done;
    l = cholmod_analyze(a, &c);
    if (!l || !cholmod_factorize(a, l, &c) || l->minor != (size_t)n) goto done;
    b = cholmod_allocate_dense(n, 1, n, CHOLMOD_REAL, &c);
    if (!b) goto done;
    memcpy(b->x, rhs, n * sizeof(double));
    x = cholmod_solve(CHOLMOD_A, l, b, &c);
    if (!x || c.status != CHOLMOD_OK) goto done;
    memcpy(rhs, x->x, n * sizeof(double));
    ok = 1;
done:
    cholmod_free_dense(&x, &c);
    cholmod_free_dense(&b, &c);
    cholmod_free_factor(&l, &c);
    cholmod_free_sparse(&a, &c);
    cholmod_free_triplet(&t, &c);
    cholmod_finish(&c);
    return ok;
}
