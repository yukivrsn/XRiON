using UnityEngine;

public class ModeManager : MonoBehaviour
{
    [Header("References")]
    public RoverController rover;
    public PassthroughToggle passthrough;

    private bool roverEnabled = true;

    // ------------------------------------------
    // PASSTHROUGH TOGGLE
    // ------------------------------------------
    public void SetAR() => passthrough?.SetAR();
    public void SetVR() => passthrough?.SetVR();

    // ------------------------------------------
    // MOVEMENT COMMANDS
    // ------------------------------------------
    public void MoveForward()
    {
        if (roverEnabled) rover.Forward();
    }

    public void MoveBackward()
    {
        if (roverEnabled) rover.Backward();
    }

    public void TurnLeft()
    {
        if (roverEnabled) rover.Left();
    }

    public void TurnRight()
    {
        if (roverEnabled) rover.Right();
    }

    public void Stop()
    {
        rover.Stop();
    }

    // ------------------------------------------
    // SPEED
    // ------------------------------------------
    public void SetSpeed(float speed)
    {
        rover.OnSpeedChanged(speed);
    }

    // ------------------------------------------
    // ENABLE / DISABLE ROVER
    // ------------------------------------------
    public void ToggleRover()
    {
        roverEnabled = !roverEnabled;
        if (!roverEnabled)
            rover.Stop();
    }

    // ------------------------------------------
    // SHUTDOWN
    // ------------------------------------------
    public void ShutdownPi()
    {
        rover.ShutdownPi();
    }
}
