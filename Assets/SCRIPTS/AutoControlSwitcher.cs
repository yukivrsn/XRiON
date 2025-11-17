using UnityEngine;
using UnityEngine.XR;

public class AutoControlSwitcher : MonoBehaviour
{
    bool lastHandTracked = false;
    bool lastControllerActive = false;

    void Update()
    {
        bool handTracked = IsHandTrackingActive();
        bool controllerActive = IsControllerActive();

        if (handTracked != lastHandTracked)
        {
            if (handTracked)
            {
                // switch to hand tracking
                ControlModeManager.SetMode(ControlMode.HandTracking);
            }
            lastHandTracked = handTracked;
        }

        if (controllerActive != lastControllerActive)
        {
            if (controllerActive)
            {
                // switch to controller mode
                ControlModeManager.SetMode(ControlMode.Controller);
            }
            lastControllerActive = controllerActive;
        }
    }

    bool IsHandTrackingActive()
    {
        InputDevice leftHand = InputDevices.GetDeviceAtXRNode(XRNode.LeftHand);
        InputDevice rightHand = InputDevices.GetDeviceAtXRNode(XRNode.RightHand);

        return (leftHand.isValid || rightHand.isValid);
    }

    bool IsControllerActive()
    {
        InputDevice left = InputDevices.GetDeviceAtXRNode(XRNode.LeftHand);
        InputDevice right = InputDevices.GetDeviceAtXRNode(XRNode.RightHand);

        bool leftHasTrigger = left.TryGetFeatureValue(CommonUsages.trigger, out float _);
        bool rightHasTrigger = right.TryGetFeatureValue(CommonUsages.trigger, out float _);

        // if trigger exists → means a controller is active
        return leftHasTrigger || rightHasTrigger;
    }
}
