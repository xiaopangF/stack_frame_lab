#include <errno.h>
#include <stdint.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>

typedef struct Node {
    int value;
    struct Node *left;
    struct Node *right;
} Node;

static volatile unsigned long long visit_count;
static uintptr_t first_frame;
static uintptr_t last_frame;

static Node *make_left_chain(int depth)
{
    Node *root = NULL;

    for (int i = depth; i >= 1; --i) {
        Node *node = (Node *)calloc(1, sizeof(*node));
        if (node == NULL) {
            fprintf(stderr, "calloc failed at node %d: %s\n", i, strerror(errno));
            exit(2);
        }
        node->value = i;
        node->left = root;
        root = node;
    }

    return root;
}

static void free_left_chain(Node *root)
{
    while (root != NULL) {
        Node *next = root->left;
        free(root);
        root = next;
    }
}

__attribute__((noinline))
static void dfs_rec(Node *root, int depth)
{
    volatile unsigned char padding[32];
    padding[0] = (unsigned char)depth;
    padding[sizeof(padding) - 1] = (unsigned char)(depth >> 8);

    if (root == NULL) {
        return;
    }

    uintptr_t frame = (uintptr_t)__builtin_frame_address(0);
    if (first_frame == 0) {
        first_frame = frame;
    }
    last_frame = frame;

    visit_count += (unsigned)root->value + padding[0] + padding[sizeof(padding) - 1];
    dfs_rec(root->left, depth + 1);
    dfs_rec(root->right, depth + 1);
}

static void dfs_iter(Node *root, int capacity)
{
    Node **stack = (Node **)malloc((size_t)capacity * sizeof(*stack));
    int top = 0;

    if (stack == NULL) {
        fprintf(stderr, "malloc stack failed: %s\n", strerror(errno));
        exit(2);
    }

    if (root != NULL) {
        stack[top++] = root;
    }

    while (top > 0) {
        Node *node = stack[--top];
        visit_count += (unsigned)node->value;

        if (node->right != NULL) {
            if (top >= capacity) {
                fprintf(stderr, "explicit stack overflow\n");
                exit(3);
            }
            stack[top++] = node->right;
        }

        if (node->left != NULL) {
            if (top >= capacity) {
                fprintf(stderr, "explicit stack overflow\n");
                exit(3);
            }
            stack[top++] = node->left;
        }
    }

    free(stack);
}

static void usage(const char *argv0)
{
    fprintf(stderr, "usage: %s rec|iter [depth]\n", argv0);
}

int main(int argc, char **argv)
{
    int depth = 100000;

    if (argc < 2) {
        usage(argv[0]);
        return 1;
    }

    if (argc > 2) {
        depth = atoi(argv[2]);
        if (depth <= 0) {
            fprintf(stderr, "depth must be positive\n");
            return 1;
        }
    }

    Node *root = make_left_chain(depth);

    if (strcmp(argv[1], "rec") == 0) {
        dfs_rec(root, 0);
        if (first_frame != 0 && last_frame != 0) {
            unsigned long long bytes =
                first_frame > last_frame
                    ? (unsigned long long)(first_frame - last_frame)
                    : (unsigned long long)(last_frame - first_frame);
            printf("approx frame-span bytes: %llu for depth %d\n", bytes, depth);
            printf("approx bytes per recursive level: %.2f\n", (double)bytes / depth);
        }
    } else if (strcmp(argv[1], "iter") == 0) {
        dfs_iter(root, depth + 8);
    } else {
        usage(argv[0]);
        free_left_chain(root);
        return 1;
    }

    printf("mode=%s depth=%d visit_count=%llu\n", argv[1], depth, visit_count);
    free_left_chain(root);
    return 0;
}
