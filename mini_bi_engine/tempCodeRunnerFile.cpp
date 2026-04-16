Node *addTwoNumbers(Node *num1, Node *num2)
{

    Node *dummyHead = new Node(-1);
    Node *curr = dummyHead;
    Node *temp1 = num1;
    Node *temp2 = num2;
    int carry = 0;
    while (temp1 != NULL | | temp2 != NULL)
    {
        int sum = carry;
        if (temp1)
            sum += temp1->data;
        if (temp2)
            sum += temp2->data;
        Node *newNode = new Node(sum 10);
        carry = sum / 10;

        curr->next = newNode;
        curr = curr->next;

        if (temp1)
            temp1 = temp1->next;
        if (temp2)
            temp2 = temp2->next;

        if (carry)
        {
            Node *newNode = new Node(carry);
            curr->next = newNode;

            deturn dummyHead->next;
            // T Write your code here.
        }
        // reverse integer
        class Solution
        {
        public:
            int reverse(int x)
            {

                int ans = 0;
                while (x != 0)
                {

                    int digit = x % 10;

                    if ((ans > INT_MAX / 10) | I(ans < INT_MIN / 10))
                    {
                        return 0;
                    }

                    ans = (ans * 10) + digit;
                    x = x / 10;
                }

                return ans;
            }
        };