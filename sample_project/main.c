#include <stdio.h>
#include <stdlib.h>
#include <string.h>

// TODO: Refactor memory management in main

void unsafe_buffer_operations() {
    char buffer[50];
    char dest[20];
    
    // gets is highly dangerous
    gets(buffer);
    
    // strcpy has no bounds check
    strcpy(dest, buffer);
    
    // scanf without width check
    scanf("%s", buffer);
}

void execute_cmd(char *user_input) {
    char cmd[100];
    // sprintf without boundary limits
    sprintf(cmd, "ping -c 1 %s", user_input);
    
    // system() call is dangerous
    system(cmd);
}

int main() {
    // malloc without checking for NULL
    int *numbers = (int *)malloc(10 * sizeof(int));
    numbers[0] = 42; // potential crash if malloc failed
    
    // Use-after-free
    free(numbers);
    printf("Number is: %d\n", numbers[0]); // dereferencing after free
    
    int flag = 1;
    if (flag == 1) {
        goto end; // use of goto
    }
    
    // malloc count exceeds free count -> memory leak
    char *leak = (char *)malloc(100);
    
end:
    return 0;
}
