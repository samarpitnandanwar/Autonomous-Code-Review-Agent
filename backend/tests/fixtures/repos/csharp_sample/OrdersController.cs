using System;
using System.Diagnostics;

public class OrdersController
{
    private string ApiKey = "hardcoded-azure-key-123456";

    public void Run(string cmd)
    {
        Process.Start(cmd);
    }
}
